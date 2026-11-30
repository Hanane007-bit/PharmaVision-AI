import { useCallback, useEffect, useState } from 'react'

const emptyMedication = {
  name: '', brand: '', active_ingredient: '', dosage: '', form: '',
  category: '', description: '', keywords: '',
}

function apiErrorMessage(payload, fallback) {
  const detail = payload?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map(({ loc, msg }) => `${loc?.slice(1).join(' → ') || 'Champ'} : ${msg || 'valeur invalide'}`)
      .join(' · ')
  }
  if (detail && typeof detail === 'object') {
    return detail.message || JSON.stringify(detail)
  }
  return fallback
}

function MedicationCatalog({ apiBase }) {
  const [medications, setMedications] = useState([])
  const [search, setSearch] = useState('')
  const [adminKey, setAdminKey] = useState('')
  const [form, setForm] = useState(emptyMedication)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState(null)
  const [editingId, setEditingId] = useState(null)

  const loadMedications = useCallback(async (term = '') => {
    setLoading(true)
    try {
      const suffix = term.trim() ? `?search=${encodeURIComponent(term.trim())}` : ''
      const response = await fetch(`${apiBase}/medications${suffix}`)
      if (!response.ok) throw new Error('Impossible de charger le catalogue.')
      setMedications(await response.json())
    } catch (error) {
      setMessage({ type: 'error', text: error.message })
    } finally {
      setLoading(false)
    }
  }, [apiBase])

  useEffect(() => { loadMedications() }, [loadMedications])

  const submitSearch = (event) => {
    event.preventDefault()
    loadMedications(search)
  }

  const updateForm = (event) => {
    const { name, value } = event.target
    setForm(previous => ({ ...previous, [name]: value }))
  }

  const saveMedication = async (event) => {
    event.preventDefault()
    setMessage(null)
    if (!adminKey) {
      setMessage({ type: 'error', text: 'Saisissez la clé administrateur pour modifier le catalogue.' })
      return
    }
    setSaving(true)
    try {
      const payload = {
        ...form,
        keywords: form.keywords.split(',').map(keyword => keyword.trim()).filter(Boolean),
      }
      const response = await fetch(`${apiBase}/medications${editingId ? `/${editingId}` : ''}`, {
        method: editingId ? 'PUT' : 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Admin-Key': adminKey },
        body: JSON.stringify(payload),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(apiErrorMessage(data, 'Création impossible.'))
      setForm(emptyMedication)
      setEditingId(null)
      setMessage({ type: 'success', text: editingId ? `${data.name} a été modifié.` : `${data.name} a été ajouté au catalogue.` })
      loadMedications(search)
    } catch (error) {
      setMessage({ type: 'error', text: error.message })
    } finally {
      setSaving(false)
    }
  }

  const editMedication = (medication) => {
    setEditingId(medication.id)
    setForm({ ...emptyMedication, ...medication, keywords: (medication.keywords || []).join(', ') })
    setMessage(null)
  }

  const cancelEdit = () => {
    setEditingId(null)
    setForm(emptyMedication)
  }

  const deleteMedication = async (medication) => {
    if (!adminKey) {
      setMessage({ type: 'error', text: 'Saisissez la clé administrateur pour supprimer un médicament.' })
      return
    }
    if (!window.confirm(`Supprimer « ${medication.name} » ?`)) return
    try {
      const response = await fetch(`${apiBase}/medications/${medication.id}`, {
        method: 'DELETE', headers: { 'X-Admin-Key': adminKey },
      })
      if (!response.ok) {
        const data = await response.json()
        throw new Error(apiErrorMessage(data, 'Suppression impossible.'))
      }
      setMessage({ type: 'success', text: `${medication.name} a été supprimé.` })
      loadMedications(search)
    } catch (error) {
      setMessage({ type: 'error', text: error.message })
    }
  }

  return (
    <section className="catalogue-page">
      <div className="catalogue-heading">
        <div>
          <p className="eyebrow">PostgreSQL · catalogue dynamique</p>
          <h2>Gestion des médicaments</h2>
          <p>Ajoutez ou retirez un produit : les changements sont immédiatement utilisés par l’analyse.</p>
        </div>
      </div>

      {message && <p className={`catalogue-message ${message.type}`}>{message.text}</p>}

      <div className="catalogue-grid">
        <div className="catalogue-card">
          <h3>Catalogue ({medications.length})</h3>
          <form className="catalogue-search" onSubmit={submitSearch}>
            <input value={search} onChange={event => setSearch(event.target.value)} placeholder="Nom, marque ou principe actif" />
            <button className="btn btn-secondary" type="submit">Rechercher</button>
          </form>
          {loading ? <p className="catalogue-empty">Chargement…</p> : (
            <div className="medication-list">
              {medications.map(medication => (
                <article className="medication-row" key={medication.id}>
                  <div>
                    <strong>{medication.name}</strong>
                    <p>{[medication.active_ingredient, medication.dosage, medication.form].filter(Boolean).join(' · ')}</p>
                    <span>{medication.category || 'Sans catégorie'}</span>
                  </div>
                  <div className="catalogue-actions">
                    <button className="catalogue-edit" type="button" onClick={() => editMedication(medication)}>Modifier</button>
                    <button className="catalogue-delete" type="button" onClick={() => deleteMedication(medication)} aria-label={`Supprimer ${medication.name}`}>Supprimer</button>
                  </div>
                </article>
              ))}
              {!medications.length && <p className="catalogue-empty">Aucun médicament trouvé.</p>}
            </div>
          )}
        </div>

        <form className="catalogue-card medication-form" onSubmit={saveMedication}>
          <h3>{editingId ? 'Modifier un médicament' : 'Ajouter un médicament'}</h3>
          <label>Clé administrateur<input type="password" value={adminKey} onChange={event => setAdminKey(event.target.value)} placeholder="ADMIN_API_KEY" autoComplete="off" /></label>
          <label>Nom *<input required name="name" value={form.name} onChange={updateForm} placeholder="Ex. Doliprane 500 mg" /></label>
          <div className="form-columns">
            <label>Marque<input name="brand" value={form.brand} onChange={updateForm} /></label>
            <label>Dosage<input name="dosage" value={form.dosage} onChange={updateForm} placeholder="500 mg" /></label>
            <label>Principe actif<input name="active_ingredient" value={form.active_ingredient} onChange={updateForm} /></label>
            <label>Forme<input name="form" value={form.form} onChange={updateForm} placeholder="Comprimés" /></label>
          </div>
          <label>Catégorie<input name="category" value={form.category} onChange={updateForm} placeholder="Antalgique" /></label>
          <label>Mots-clés <small>(séparés par des virgules)</small><input name="keywords" value={form.keywords} onChange={updateForm} placeholder="douleur, paracetamol, 500" /></label>
          <label>Description<textarea name="description" value={form.description} onChange={updateForm} rows="3" /></label>
          <div className="catalogue-form-actions">
            <button className="btn btn-primary" type="submit" disabled={saving}>{saving ? 'Enregistrement…' : editingId ? 'Enregistrer les modifications' : 'Ajouter au catalogue'}</button>
            {editingId && <button className="btn btn-secondary" type="button" onClick={cancelEdit}>Annuler</button>}
          </div>
        </form>
      </div>
    </section>
  )
}

export default MedicationCatalog
