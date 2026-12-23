import { useState } from 'react'

const emptyMedication = { name: '', brand: '', active_ingredient: '', dosage: '', form: '', category: '', description: '', keywords: '' }

function MedicationCreate({ apiBase, onCreated }) {
  const [form, setForm] = useState(emptyMedication)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState(null)
  const [importing, setImporting] = useState(false)
  const update = event => setForm(current => ({ ...current, [event.target.name]: event.target.value }))

  const save = async event => {
    event.preventDefault()
    setSaving(true); setMessage(null)
    try {
      const response = await fetch(`${apiBase}/medications`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` },
        body: JSON.stringify({ ...form, keywords: form.keywords.split(',').map(value => value.trim()).filter(Boolean) }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Impossible d’ajouter le médicament.')
      setForm(emptyMedication)
      setMessage(`« ${data.name} » a été ajouté au catalogue.`)
    } catch (error) { setMessage(error.message) } finally { setSaving(false) }
  }

  const importFile = async event => {
    const file = event.target.files?.[0]
    if (!file) return
    setImporting(true); setMessage(null)
    try {
      const data = new FormData()
      data.append('file', file)
      const response = await fetch(`${apiBase}/admin/medications/import`, { method: 'POST', headers: { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }, body: data })
      const result = await response.json()
      if (!response.ok) throw new Error(result.detail || 'Import impossible.')
      setMessage(`${result.imported} médicament(s) importé(s).`)
    } catch (error) { setMessage(error.message) } finally { setImporting(false); event.target.value = '' }
  }

  return <section className="medication-create-page">
    <div className="catalogue-heading"><p className="eyebrow">Administration du catalogue</p><h2>Ajouter un médicament</h2><p>Créez une nouvelle fiche dans le catalogue.</p></div>
    {message && <p className={`catalogue-message ${/(ajouté|importé)/.test(message) ? 'success' : 'error'}`}>{message}</p>}
    <section className="catalogue-card import-card"><h3>Importer un catalogue</h3><p>Formats acceptés : CSV, JSON ou XLSX. Les colonnes utilisent les noms du formulaire (par exemple <code>name</code>, <code>brand</code>, <code>dosage</code>).</p><label className="upload-label">{importing ? 'Importation…' : 'Choisir un fichier à importer'}<input type="file" accept=".csv,.json,.xlsx" onChange={importFile} disabled={importing} /></label></section>
    <form className="catalogue-card medication-form medication-create-form" onSubmit={save}>
      <label>Nom *<input required name="name" value={form.name} onChange={update} autoFocus /></label>
      <div className="form-columns"><label>Marque<input name="brand" value={form.brand} onChange={update} /></label><label>Dosage<input name="dosage" value={form.dosage} onChange={update} /></label><label>Principe actif<input name="active_ingredient" value={form.active_ingredient} onChange={update} /></label><label>Forme<input name="form" value={form.form} onChange={update} /></label></div>
      <label>Catégorie<input name="category" value={form.category} onChange={update} /></label>
      <label>Mots-clés <small>Séparez les mots-clés par des virgules.</small><input name="keywords" value={form.keywords} onChange={update} /></label>
      <label>Description<textarea name="description" value={form.description} onChange={update} rows="5" /></label>
      <div className="catalogue-form-actions"><button className="btn btn-primary" disabled={saving}>{saving ? 'Enregistrement…' : 'Ajouter le médicament'}</button><button className="btn btn-secondary" type="button" onClick={() => { setForm(emptyMedication); setMessage(null) }}>Réinitialiser</button><button className="catalogue-edit" type="button" onClick={onCreated}>Retour au catalogue</button></div>
    </form>
  </section>
}

export default MedicationCreate
