import { useCallback, useEffect, useMemo, useState } from 'react'
import { loadMedications } from '../services/catalogue'

const emptyMedication = { name: '', brand: '', active_ingredient: '', dosage: '', form: '', category: '', description: '', keywords: '' }
const t = { title: 'Catalogue de médicaments', intro: 'Recherchez, filtrez, consultez et comparez les médicaments.', search: 'Nom, marque ou principe actif', all: 'Tous', reset: 'Réinitialiser', ingredient: 'Principe actif', form: 'Forme', dosage: 'Dosage', category: 'Catégorie', results: 'résultats', view: 'Voir la fiche', edit: 'Modifier', remove: 'Supprimer', close: 'Fermer', general: 'Informations', posology: 'Posologie', contra: 'Contre-indications', effects: 'Effets indésirables', storage: 'Conservation', presentation: 'Présentation', indications: 'Indications', price: 'Prix public', status: 'Statut', source: 'Source', compare: 'Comparer les médicaments', choose: 'Choisir un médicament avec le même principe actif', none: 'Information non renseignée.', noResults: 'Aucun médicament trouvé.', loading: 'Chargement…', admin: 'Administration du catalogue', save: 'Enregistrer', cancel: 'Annuler' }
const filterFields = ['active_ingredient', 'form', 'dosage', 'category']

const unique = (items, field) => [...new Set(items.map(item => item[field]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'fr'))
const list = value => Array.isArray(value) ? value.filter(Boolean) : []

function MedicationCatalog({ apiBase, isAdmin = false }) {
  const [medications, setMedications] = useState([])
  const [search, setSearch] = useState('')
  const [filters, setFilters] = useState({ active_ingredient: '', form: '', dosage: '', category: '' })
  const [selected, setSelected] = useState(null)
  const [tab, setTab] = useState('general')
  const [comparisonId, setComparisonId] = useState('')
  const [form, setForm] = useState(emptyMedication)
  const [editingId, setEditingId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    try { setMedications(await loadMedications(apiBase, localStorage.getItem('pharmavision_token'))); setMessage(current => current?.type === 'error' ? null : current) }
    catch (error) { setMessage({ type: 'error', text: error instanceof TypeError ? 'Impossible de joindre le serveur. Vérifiez votre connexion et réessayez.' : error.message }) } finally { setLoading(false) }
  }, [apiBase])
  useEffect(() => { load() }, [load])

  const options = useMemo(() => Object.fromEntries(filterFields.map(key => [key, unique(medications, key)])), [medications])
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
    if (!isAdmin) return setMessage({ type: 'error', text: 'Administrator role required.' })
    setSaving(true)
    try {
      const payload = { ...form, keywords: form.keywords.split(',').map(x => x.trim()).filter(Boolean) }
      const token = localStorage.getItem('pharmavision_token') || ''
      const response = await fetch(`${apiBase}/medications${editingId ? `/${editingId}` : ''}`, { method: editingId ? 'PUT' : 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }, body: JSON.stringify(payload) })
      const data = await response.json(); if (!response.ok) throw new Error(data.detail || 'Unable to save medication.')
      setForm(emptyMedication); setEditingId(null); setMessage({ type: 'success', text: data.name }); load()
    } catch (error) { setMessage({ type: 'error', text: error.message }) } finally { setSaving(false) }
  }
  const remove = async medication => {
    if (!isAdmin || !window.confirm(`${t.remove} « ${medication.name} » ?`)) return
    const token = localStorage.getItem('pharmavision_token') || ''
    const response = await fetch(`${apiBase}/medications/${medication.id}`, { method: 'DELETE', headers: { Authorization: `Bearer ${token}` } })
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

  return <section className="catalogue-page">
    <div className="catalogue-heading"><p className="eyebrow">PostgreSQL · catalogue dynamique</p><h2>{t.title}</h2><p>{t.intro}</p></div>
    {message && <div className={`catalogue-message ${message.type}`} role={message.type === 'error' ? 'alert' : 'status'}>{message.text}{message.type === 'error' && <button className="catalogue-edit" type="button" onClick={load} disabled={loading}>Réessayer</button>}</div>}
    {isAdmin && editingId && <form className="catalogue-card medication-form catalogue-admin catalogue-admin-top" onSubmit={save}><h3>{t.edit}</h3><label>Nom *<input required name="name" value={form.name} onChange={updateField} /></label><div className="form-columns"><label>Marque<input name="brand" value={form.brand} onChange={updateField} /></label><label>{t.dosage}<input name="dosage" value={form.dosage} onChange={updateField} /></label><label>{t.ingredient}<input name="active_ingredient" value={form.active_ingredient} onChange={updateField} /></label><label>{t.form}<input name="form" value={form.form} onChange={updateField} /></label></div><label>{t.category}<input name="category" value={form.category} onChange={updateField} /></label><label>Mots-clés<input name="keywords" value={form.keywords} onChange={updateField} /></label><label>Description<textarea name="description" value={form.description} onChange={updateField} rows="3" /></label><div className="catalogue-form-actions"><button className="btn btn-primary" disabled={saving}>{saving ? t.loading : t.save}</button><button type="button" className="btn btn-secondary" onClick={() => { setEditingId(null); setForm(emptyMedication) }}>{t.cancel}</button></div></form>}
    <section className="catalogue-card catalogue-filter-card"><div className="catalogue-search"><input value={search} onChange={event => setSearch(event.target.value)} placeholder={t.search} /><button className="btn btn-secondary" type="button" onClick={() => { setSearch(''); setFilters({ active_ingredient: '', form: '', dosage: '', category: '' }) }}>{t.reset}</button></div><div className="catalogue-filters">{Object.entries(options).map(([key, entries]) => <label key={key}>{t[key === 'active_ingredient' ? 'ingredient' : key]}<select name={key} value={filters[key]} onChange={event => setFilters({ ...filters, [key]: event.target.value })}><option value="">{t.all}</option>{entries.map(entry => <option key={entry}>{entry}</option>)}</select></label>)}</div></section>
    <div className="catalogue-grid catalogue-enhanced-grid"><section className="catalogue-card"><h3>{filtered.length} {t.results}</h3>{loading ? <p className="catalogue-empty">{t.loading}</p> : <div className="medication-list">{filtered.map(medication => <article className={`medication-row ${selected?.id === medication.id ? 'selected' : ''}`} key={medication.id}><div><strong>{medication.name}</strong><p>{[medication.active_ingredient, medication.dosage, medication.form].filter(Boolean).join(' · ')}</p><span>{medication.category || t.none}</span></div><div className="catalogue-actions"><button className="catalogue-edit" type="button" onClick={() => choose(medication)}>{t.view}</button>{isAdmin && <><button className="catalogue-edit" type="button" onClick={() => edit(medication)}>{t.edit}</button><button className="catalogue-delete" type="button" onClick={() => remove(medication)}>{t.remove}</button></>}</div></article>)}{!filtered.length && message?.type !== 'error' && <p className="catalogue-empty">{t.noResults}</p>}</div>}</section>
    <section className="catalogue-card medication-detail">{selected ? <><div className="detail-title"><div><h3>{selected.name}</h3><p>{[selected.brand, selected.active_ingredient, selected.dosage, selected.form].filter(Boolean).join(' · ')}</p></div><button className="catalogue-edit" onClick={() => setSelected(null)}>{t.close}</button></div><div className="detail-tabs">{[['general', t.general], ['posology', t.posology], ['contra', t.contra], ['effects', t.effects], ['storage', t.storage]].map(([id, name]) => <button className={tab === id ? 'active' : ''} type="button" onClick={() => setTab(id)} key={id}>{name}</button>)}</div><div className="detail-content">{detail()}</div><div className="comparison"><h4>{t.compare}</h4>{comparable.length ? <><select value={comparisonId} onChange={event => setComparisonId(event.target.value)}><option value="">{t.choose}</option>{comparable.map(m => <option key={m.id} value={m.id}>{m.name} · {m.dosage || ''}</option>)}</select>{comparison && <div className="comparison-grid"><Compare medication={selected} t={t} /><Compare medication={comparison} t={t} /></div>}</> : <p className="catalogue-empty">{t.none}</p>}</div></> : <p className="catalogue-empty">{t.view}</p>}</section></div>
  </section>
}

function Compare({ medication, t }) { return <article><strong>{medication.name}</strong><p>{medication.dosage || '—'} · {medication.form || '—'}</p><p>{medication.presentation || '—'}</p><p>{t.price}: {medication.ppv != null ? `${medication.ppv} ${medication.price_currency || 'MAD'}` : '—'}</p><p>{medication.description || '—'}</p></article> }
export default MedicationCatalog
