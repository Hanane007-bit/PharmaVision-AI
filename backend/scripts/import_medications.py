"""Import a medicine catalogue from a JSON, CSV or XLSX file into PostgreSQL.

The importer never deletes records. Existing medicines are left untouched unless
--update-existing is explicitly provided. Use --dry-run before every first import.
"""

import argparse
import csv
import json
import sys
import unicodedata
from pathlib import Path
from typing import Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import Medication, SessionLocal, initialize_database, make_product_key  # noqa: E402


ALIASES = {
    "name": ("brand name", "product name", "name", "generic name", "nom", "denomination", "denomination du medicament", "nom du medicament", "nom commercial", "medicament", "specialite", "designation", "spl product data elements"),
    "brand": ("brand", "marque", "manufacturer name", "laboratoire", "titulaire", "fabricant"),
    "active_ingredient": ("active ingredient", "active ingredients", "active ingredient name", "substance name", "ingredients", "principe actif", "principes actifs", "substance active", "substances actives", "dci", "composition"),
    "dosage": ("dosage", "dose", "strength", "dosage unitaire"),
    "form": ("dosage form", "form", "forme", "forme pharmaceutique", "presentation"),
    "category": ("product type", "category", "categorie", "classe therapeutique", "classe", "purpose"),
    "description": ("description", "indications and usage", "intended use of the device", "indication", "indications", "purpose"),
    "keywords": ("keywords", "mots cles", "mots-cles", "keywords ocr"),
    "presentation": ("presentation", "conditionnement", "packaging"),
    "product_key": ("product key", "product_key"),
    "commercialization_status": ("commercialization status", "commercialisation status", "statut de commercialisation", "statut"),
}


def normalise(value: object) -> str:
    value = str(value or "").strip().lower()
    value = unicodedata.normalize("NFD", value)
    value = "".join(char for char in value if unicodedata.category(char) != "Mn")
    return " ".join(value.replace("_", " ").replace("-", " ").split())


def clean(value: object) -> str:
    if isinstance(value, list):
        return ", ".join(clean(item) for item in value if clean(item))
    return " ".join(str(value or "").strip().split())


def optional_number(value: object) -> float | None:
    """Keep a numeric price when supplied; empty values remain null."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def short_label_name(value: str) -> str:
    """Keep the readable beginning of a raw OpenFDA label product string."""
    words = value.split()
    for index, word in enumerate(words):
        if index >= 2 and word.isupper() and len(word) > 2:
            return " ".join(words[:index])
    return value


def json_rows(value: object) -> list[dict]:
    """Extract a list of records from common JSON dataset layouts."""
    if isinstance(value, list) and all(isinstance(item, dict) for item in value):
        return value
    if isinstance(value, dict):
        for key in ("medications", "medicaments", "drugs", "data", "results", "items"):
            rows = value.get(key)
            if isinstance(rows, list) and all(isinstance(item, dict) for item in rows):
                return rows
    raise ValueError(
        "Structure JSON non reconnue. Le fichier doit contenir une liste de médicaments, "
        "ou une clé medications, drugs, data, results ou items contenant cette liste."
    )


def source_rows(source: Path) -> Iterable[dict]:
    if source.suffix.lower() == ".json":
        with source.open(encoding="utf-8-sig") as file:
            yield from json_rows(json.load(file))
        return

    if source.suffix.lower() == ".csv":
        with source.open(encoding="utf-8-sig", newline="") as file:
            sample = file.read(4096)
            file.seek(0)
            dialect = csv.Sniffer().sniff(sample, delimiters=";,\t,")
            yield from csv.DictReader(file, dialect=dialect)
        return

    if source.suffix.lower() in {".xlsx", ".xlsm"}:
        try:
            from openpyxl import load_workbook
        except ImportError as error:
            raise RuntimeError("Installez openpyxl : pip install -r requirements.txt") from error
        workbook = load_workbook(source, read_only=True, data_only=True)
        sheet = workbook.active
        rows = sheet.iter_rows(values_only=True)
        headers = next(rows, None)
        if not headers:
            return
        headers = [str(header or "") for header in headers]
        for row in rows:
            yield dict(zip(headers, row))
        return

    raise ValueError("Format non pris en charge. Utilisez un fichier .json, .csv, .xlsx ou .xlsm.")


def map_row(row: dict, default_category: str, source_name: str) -> dict | None:
    merged = dict(row)
    if isinstance(row.get("openfda"), dict):
        # OpenFDA label datasets store standard fields under this object.
        merged.update(row["openfda"])
    indexed = {normalise(key): clean(value) for key, value in merged.items()}

    def find(field: str) -> str:
        for alias in ALIASES[field]:
            if indexed.get(alias):
                return indexed[alias]
        return ""

    raw_label = indexed.get("spl product data elements", "")
    name = find("name")
    if name == raw_label:
        name = short_label_name(name)
    if not name:
        return None
    raw_keywords = row.get("keywords")
    if isinstance(raw_keywords, list):
        keywords = [clean(word).lower() for word in raw_keywords if clean(word)]
    else:
        keywords = [word.strip() for word in find("keywords").replace(";", ",").split(",") if word.strip()]
    keywords.extend([name, find("brand"), find("active_ingredient")])
    keywords = list(dict.fromkeys(keyword.lower() for keyword in keywords if keyword))

    # AMMPS exports use null to mean that clinical metadata was not supplied.
    # Preserve that distinction instead of replacing it with placeholder text.
    is_catalogue_record = any(key in row for key in (
        "product_key", "presentation", "ppv", "ph", "commercialization_status", "source",
    ))
    presentation = find("presentation") or None
    active_ingredient = find("active_ingredient") or None
    dosage = find("dosage") or None
    form = find("form") or None
    product_key = find("product_key") or make_product_key(
        name, dosage, form, presentation, active_ingredient,
    )

    return {
        "product_key": product_key[:255],
        "name": name[:255],
        "brand": (find("brand") or None)[:120] if find("brand") else None,
        "active_ingredient": active_ingredient[:255] if active_ingredient else None,
        "dosage": dosage[:100] if dosage else None,
        "form": form[:120] if form else None,
        "presentation": presentation,
        "category": (find("category") or (None if is_catalogue_record else default_category)),
        "description": find("description") or (None if is_catalogue_record else f"Importé depuis {source_name}. À compléter et valider."),
        "keywords": keywords,
        "ppv": optional_number(row.get("ppv")),
        "ph": optional_number(row.get("ph")),
        "price_currency": clean(row.get("price_currency")) or None,
        "commercialization_status": find("commercialization_status") or None,
        "source": row.get("source") if isinstance(row.get("source"), dict) else None,
        "detailed_info": row.get("detailed_info") if isinstance(row.get("detailed_info"), dict) else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Importe un catalogue de médicaments dans PostgreSQL.")
    parser.add_argument("source", type=Path, help="Chemin du fichier JSON, CSV ou XLSX téléchargé.")
    parser.add_argument("--dry-run", action="store_true", help="Valide et affiche le résultat sans écrire en base.")
    parser.add_argument("--update-existing", action="store_true", help="Met à jour les champs de base des médicaments déjà présents.")
    parser.add_argument("--default-category", default="À classifier", help="Catégorie appliquée lorsqu’elle est absente.")
    parser.add_argument("--limit", type=int, default=0, help="Nombre maximal de lignes à importer (0 = toutes).")
    args = parser.parse_args()

    if not args.source.is_file():
        parser.error(f"Fichier introuvable : {args.source}")

    mapped, skipped = [], 0
    for row in source_rows(args.source):
        medication = map_row(row, args.default_category, args.source.name)
        if medication:
            mapped.append(medication)
        else:
            skipped += 1
        if args.limit and len(mapped) >= args.limit:
            break

    print(f"{len(mapped)} médicament(s) valide(s), {skipped} ligne(s) ignorée(s).")
    for medication in mapped[:3]:
        print(f"  - {medication['name']} | {medication['active_ingredient'] or 'principe actif absent'}")
    if args.dry_run:
        print("Aucune donnée écrite (--dry-run).")
        return 0

    initialize_database()
    created = updated = duplicates = 0
    with SessionLocal() as db:
        # product_key includes strength/presentation, unlike a commercial name.
        existing_by_key = {
            medication.product_key: medication
            for medication in db.query(Medication).all()
            if medication.product_key
        }
        for payload in mapped:
            key = payload["product_key"]
            existing = existing_by_key.get(key)
            if existing:
                if args.update_existing:
                    for field, value in payload.items():
                        setattr(existing, field, value)
                    updated += 1
                else:
                    duplicates += 1
                continue
            medication = Medication(**payload)
            db.add(medication)
            existing_by_key[key] = medication
            created += 1
        db.commit()
    print(f"Import terminé : {created} créé(s), {updated} mis à jour, {duplicates} doublon(s) ignoré(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
