# Configuration des secrets de production

Ne copiez jamais de clés réelles dans Git, dans un ticket ou dans une capture d'écran. Le fichier `backend/.env` est destiné au développement local et est ignoré par Git. Sur l'hébergeur, renseignez les variables dans son coffre de secrets / panneau de configuration.

## Variables obligatoires pour l'API

| Variable | Rôle | Valeur attendue |
| --- | --- | --- |
| `APP_ENV` | Active les contrôles de production | `production` |
| `DATABASE_URL` | PostgreSQL de production | URL fournie par le service PostgreSQL, avec TLS si proposé |
| `AUTH_SECRET_KEY` | Signature des sessions | Secret aléatoire d'au moins 32 caractères |
| `CORS_ORIGINS` | Frontends autorisés | Domaine HTTPS exact, p. ex. `https://app.mondomaine.ma` |
| `SAFETY_SERVICE_URL` | Adresse privée du microservice | URL interne de l'hébergeur, non publique |

`OCR_SPACE_API_KEY` et `GROQ_API_KEY` sont facultatives : sans elles, les parcours OCR, Vision ou LLM associés sont indisponibles.

## Générer les deux secrets

Exécutez cette commande sur votre machine, puis copiez le résultat dans le coffre de secrets de l'hébergeur :

```bash
openssl rand -hex 32
```

Ne placez jamais ce secret dans le frontend : toute variable Vite préfixée par `VITE_` est rendue publique dans le navigateur.

## Exemple de paramètres d'hébergement

```env
APP_ENV=production
DATABASE_URL=postgresql+psycopg://UTILISATEUR:MOT_DE_PASSE@HOTE:5432/BASE
AUTH_SECRET_KEY=<secret-genere-1>
CORS_ORIGINS=https://app.mondomaine.ma
SAFETY_SERVICE_URL=http://safety-service:8001
OCR_SPACE_API_KEY=<cle-ocr-optionnelle>
GROQ_API_KEY=<cle-groq-optionnelle>
```

Au démarrage avec `APP_ENV=production`, l'API refuse désormais de démarrer sans `DATABASE_URL`, `AUTH_SECRET_KEY` et `CORS_ORIGINS`, avec un secret d'au moins 32 caractères et des origines HTTPS explicites.

## Premier administrateur

Créez d'abord le compte depuis l'application, puis, depuis un terminal d'opérateur disposant de `DATABASE_URL`, exécutez :

```bash
backend/venv/bin/python backend/scripts/promote_admin.py admin@mondomaine.ma
```

Cette commande promeut uniquement un compte existant. Les écritures dans le catalogue demandent ensuite une session d'un compte dont le rôle est `admin` ; aucune clé administrateur n'est envoyée par le navigateur.

## Vérification avant déploiement

```bash
git ls-files | rg '(^|/)\.env($|\.)'
git check-ignore -v backend/.env backend/.env.production .env.production
```

La première commande ne doit montrer que les fichiers modèles (`.env.example`). La seconde doit confirmer que les vrais fichiers d'environnement sont ignorés.
