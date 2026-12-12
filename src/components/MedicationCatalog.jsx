import { useCallback, useEffect, useMemo, useState } from 'react'

const emptyMedication = { name: '', brand: '', active_ingredient: '', dosage: '', form: '', category: '', description: '', keywords: '' }
const translations = {
  fr: { title: 'Catalogue de médicaments', intro: 'Recherchez, filtrez, consultez et comparez les médicaments.', search: 'Nom, marque ou principe actif', all: 'Tous', reset: 'Réinitialiser', ingredient: 'Principe actif', form: 'Forme', dosage: 'Dosage', category: 'Catégorie', results: 'résultats', view: 'Voir la fiche', edit: 'Modifier', remove: 'Supprimer', close: 'Fermer', general: 'Informations', posology: 'Posologie', contra: 'Contre-indications', effects: 'Effets indésirables', storage: 'Conservation', presentation: 'Présentation', indications: 'Indications', price: 'Prix public', status: 'Statut', source: 'Source', compare: 'Comparer les médicaments', choose: 'Choisir un médicament avec le même principe actif', none: 'Information non renseignée.', noResults: 'Aucun médicament trouvé.', loading: 'Chargement…', admin: 'Administration du catalogue', key: 'Clé administrateur', save: 'Enregistrer', cancel: 'Annuler' },
  en: { title: 'Medication catalogue', intro: 'Search, filter, review and compare medications.', search: 'Name, brand or active ingredient', all: 'All', reset: 'Reset', ingredient: 'Active ingredient', form: 'Form', dosage: 'Strength', category: 'Category', results: 'results', view: 'View details', edit: 'Edit', remove: 'Delete', close: 'Close', general: 'Information', posology: 'Dosage', contra: 'Contraindications', effects: 'Side effects', storage: 'Storage', presentation: 'Packaging', indications: 'Indications', price: 'Public price', status: 'Status', source: 'Source', compare: 'Compare medications', choose: 'Choose a medication with the same active ingredient', none: 'No information provided.', noResults: 'No medication found.', loading: 'Loading…', admin: 'Catalogue administration', key: 'Administrator key', save: 'Save', cancel: 'Cancel' },
  ar: { title: 'فهرس الأدوية', intro: 'ابحث عن الأدوية وصَفِّها واطّلع على تفاصيلها وقارن بينها.', search: 'الاسم أو العلامة أو المادة الفعالة', all: 'الكل', reset: 'إعادة التعيين', ingredient: 'المادة الفعالة', form: 'الشكل الدوائي', dosage: 'التركيز', category: 'الفئة', results: 'نتيجة', view: 'عرض البطاقة', edit: 'تعديل', remove: 'حذف', close: 'إغلاق', general: 'المعلومات', posology: 'الجرعة', contra: 'موانع الاستعمال', effects: 'الآثار الجانبية', storage: 'الحفظ', presentation: 'العبوة', indications: 'الاستعمالات', price: 'السعر العمومي', status: 'الحالة', source: 'المصدر', compare: 'مقارنة الأدوية', choose: 'اختر دواءً له نفس المادة الفعالة', none: 'لا توجد معلومات متاحة.', noResults: 'لم يتم العثور على دواء.', loading: 'جارٍ التحميل…', admin: 'إدارة الفهرس', key: 'مفتاح الإدارة', save: 'حفظ', cancel: 'إلغاء' },
}

const unique = (items, field) => [...new Set(items.map(item => item[field]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'fr'))
const list = value => Array.isArray(value) ? value.filter(Boolean) : []

function MedicationCatalog({ apiBase, language = 'fr' }) {
  const t = translations[language] || translations.fr
  const [medications, setMedications] = useState([])
  const [search, setSearch] = useState('')
  const [filters, setFilters] = useState({ active_ingredient: '', form: '', dosage: '', category: '' })
  const [selected, setSelected] = useState(null)
  const [tab, setTab] = useState('general')
  const [comparisonId, setComparisonId] = useState('')
  const [adminKey, setAdminKey] = useState('')
  const [form, setForm] = useState(emptyMedication)
  const [editingId, setEditingId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    try { const response = await fetch(`${apiBase}/medications?limit=1000`); if (!response.ok) throw new Error('Impossible de charger le catalogue.'); setMedications(await response.json()) }
    catch (error) { setMessage({ type: 'error', text: error.message }) } finally { setLoading(false) }
  }, [apiBase])
  useEffect(() => { load() }, [load])

  const options = useMemo(() => Object.fromEntries(Object.keys(filters).map(key => [key, unique(medications, key)])), [medications])
  const filtered = useMemo(() => medications.filter(medication => {
    const term = search.trim().toLowerCase()
    const content = [medication.name, medication.brand, medication.active_ingredient, medication.category, ...(medication.keywords || [])].filter(Boolean).join(' ').toLowerCase()
    return (!term || content.includes(term)) && Object.entries(filters).every(([key, value]) => !value || medication[key] === value)
  }), [medications, search, filters])
  const comparable = useMemo(() => selected?.active_ingredient ? medications.filter(m => m.id !== selected.id && m.active_ingredient === selected.active_ingredient) : [], [medications, selected])
  const comparison = comparable.find(m => String(m.id) === comparisonId)
  const info = selected?.detailed_info || {}

  const choose = medication => { setSelected(medication); setTab('general'); setComparisonId('') }
  const edit = medication => { setEditingId(medication.id); setForm({ ...emptyMedication, ...medication, keywords: (medication.keywords || []).join(', ') }) }
  const save = async event => {
    event.preventDefault()
    if (!adminKey) return setMessage({ type: 'error', text: language === 'fr' ? 'Saisissez la clé administrateur.' : t.key })
    setSaving(true)
    try {
      const payload = { ...form, keywords: form.keywords.split(',').map(x => x.trim()).filter(Boolean) }
      const response = await fetch(`${apiBase}/medications${editingId ? `/${editingId}` : ''}`, { method: editingId ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json', 'X-Admin-Key': adminKey }, body: JSON.stringify(payload) })
      const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Unable to save medication.')
      setForm(emptyMedication); setEditingId(null); setMessage({ type: 'success', text: data.name }); load()
    } catch (error) { setMessage({ type: 'error', text: error.message }) } finally { setSaving(false) }
  }
  const remove = async medication => {
    if (!adminKey || !window.confirm(`${t.remove} « ${medication.name} » ?`)) return
    const response = await fetch(`${apiBase}/medications/${medication.id}`, { method: 'DELETE', headers: { 'X-Admin-Key': adminKey } })
    if (response.ok) { if (selected?.id === medication.id) setSelected(null); load() } else setMessage({ type: 'error', text: 'Unable to delete medication.' })
  }
  const items = values => values.length ? <ul className="detail-list">{values.map((value, index) => <li key={`${value}-${index}`}>{value}</li>)}</ul> : <p className="catalogue-empty">{t.none}</p>
  const detail = () => {
    if (tab === 'posology') return <p>{info.posologie || info.instructions?.dosage || t.none}</p>
    if (tab === 'contra') return <>{items(list(info.contre_indications))}{items(list(info.avertissements))}</>
    if (tab === 'effects') return items(list(info.effets_indesirables))
    if (tab === 'storage') return <p>{info.conservation || info.storage?.conditions || t.none}</p>
    return <><p>{selected.description || t.none}</p><h4>{t.indications}</h4>{items(list(info.indications))}<dl><dt>{t.presentation}</dt><dd>{selected.presentation || t.none}</dd><dt>{t.price}</dt><dd>{selected.ppv != null ? `${selected.ppv} ${selected.price_currency || 'MAD'}` : t.none}</dd><dt>{t.status}</dt><dd>{selected.commercialization_status || t.none}</dd><dt>{t.source}</dt><dd>{selected.source?.organisme || t.none}</dd></dl></>
  }
  const updateField = event => setForm(previous => ({ ...previous, [event.target.name]: event.target.value }))

  return <section className="catalogue-page" dir={language === 'ar' ? 'rtl' : 'ltr'}>
    <div className="catalogue-heading"><p className="eyebrow">PostgreSQL · catalogue dynamique</p><h2>{t.title}</h2><p>{t.intro}</p></div>
    {message && <p className={`catalogue-message ${message.type}`}>{message.text}</p>}
    <section className="catalogue-card catalogue-filter-card"><div className="catalogue-search"><input value={search} onChange={event => setSearch(event.target.value)} placeholder={t.search} /><button className="btn btn-secondary" type="button" onClick={() => { setSearch(''); setFilters({ active_ingredient: '', form: '', dosage: '', category: '' }) }}>{t.reset}</button></div><div className="catalogue-filters">{Object.entries(options).map(([key, entries]) => <label key={key}>{t[key === 'active_ingredient' ? 'ingredient' : key]}<select name={key} value={filters[key]} onChange={event => setFilters({ ...filters, [key]: event.target.value })}><option value="">{t.all}</option>{entries.map(entry => <option key={entry}>{entry}</option>)}</select></label>)}</div></section>
    <div className="catalogue-grid catalogue-enhanced-grid"><section className="catalogue-card"><h3>{filtered.length} {t.results}</h3>{loading ? <p className="catalogue-empty">{t.loading}</p> : <div className="medication-list">{filtered.map(medication => <article className={`medication-row ${selected?.id === medication.id ? 'selected' : ''}`} key={medication.id}><div><strong>{medication.name}</strong><p>{[medication.active_ingredient, medication.dosage, medication.form].filter(Boolean).join(' · ')}</p><span>{medication.category || t.none}</span></div><div className="catalogue-actions"><button className="catalogue-edit" type="button" onClick={() => choose(medication)}>{t.view}</button><button className="catalogue-edit" type="button" onClick={() => edit(medication)}>{t.edit}</button><button className="catalogue-delete" type="button" onClick={() => remove(medication)}>{t.remove}</button></div></article>)}{!filtered.length && <p className="catalogue-empty">{t.noResults}</p>}</div>}</section>
    <section className="catalogue-card medication-detail">{selected ? <><div className="detail-title"><div><h3>{selected.name}</h3><p>{[selected.brand, selected.active_ingredient, selected.dosage, selected.form].filter(Boolean).join(' · ')}</p></div><button className="catalogue-edit" onClick={() => setSelected(null)}>{t.close}</button></div><div className="detail-tabs">{[['general', t.general], ['posology', t.posology], ['contra', t.contra], ['effects', t.effects], ['storage', t.storage]].map(([id, name]) => <button className={tab === id ? 'active' : ''} type="button" onClick={() => setTab(id)} key={id}>{name}</button>)}</div><div className="detail-content">{detail()}</div><div className="comparison"><h4>{t.compare}</h4>{comparable.length ? <><select value={comparisonId} onChange={event => setComparisonId(event.target.value)}><option value="">{t.choose}</option>{comparable.map(m => <option key={m.id} value={m.id}>{m.name} · {m.dosage || ''}</option>)}</select>{comparison && <div className="comparison-grid"><Compare medication={selected} t={t} /><Compare medication={comparison} t={t} /></div>}</> : <p className="catalogue-empty">{t.none}</p>}</div></> : <p className="catalogue-empty">{t.view}</p>}</section></div>
    <form className="catalogue-card medication-form catalogue-admin" onSubmit={save}><h3>{editingId ? t.edit : t.admin}</h3><label>{t.key}<input type="password" value={adminKey} onChange={event => setAdminKey(event.target.value)} /></label><label>Nom *<input required name="name" value={form.name} onChange={updateField} /></label><div className="form-columns"><label>Marque<input name="brand" value={form.brand} onChange={updateField} /></label><label>{t.dosage}<input name="dosage" value={form.dosage} onChange={updateField} /></label><label>{t.ingredient}<input name="active_ingredient" value={form.active_ingredient} onChange={updateField} /></label><label>{t.form}<input name="form" value={form.form} onChange={updateField} /></label></div><label>{t.category}<input name="category" value={form.category} onChange={updateField} /></label><label>Mots-clés<input name="keywords" value={form.keywords} onChange={updateField} /></label><label>Description<textarea name="description" value={form.description} onChange={updateField} rows="3" /></label><div className="catalogue-form-actions"><button className="btn btn-primary" disabled={saving}>{saving ? t.loading : t.save}</button>{editingId && <button type="button" className="btn btn-secondary" onClick={() => { setEditingId(null); setForm(emptyMedication) }}>{t.cancel}</button>}</div></form>
  </section>
}

function Compare({ medication, t }) { return <article><strong>{medication.name}</strong><p>{medication.dosage || '—'} · {medication.form || '—'}</p><p>{medication.presentation || '—'}</p><p>{t.price}: {medication.ppv != null ? `${medication.ppv} ${medication.price_currency || 'MAD'}` : '—'}</p><p>{medication.description || '—'}</p></article> }
export default MedicationCatalog
