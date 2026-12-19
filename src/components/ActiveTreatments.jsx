import { useEffect, useState } from 'react'

const blank = { name: '', active_ingredient: '', dosage: '', frequency: '', start_date: '', end_date: '', notes: '', prescription_id: '' }

export default function ActiveTreatments({ apiBase }) {
  const [token] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [treatments, setTreatments] = useState([])
  const [prescriptions, setPrescriptions] = useState([])
  const [form, setForm] = useState(blank)
  const [selectedImport, setSelectedImport] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const headers = { Authorization: `Bearer ${token}` }

  useEffect(() => {
    if (!token) return
    Promise.all([
      fetch(`${apiBase}/active-treatments`, { headers: { Authorization: `Bearer ${token}` } }),
      fetch(`${apiBase}/prescriptions`, { headers: { Authorization: `Bearer ${token}` } }),
    ]).then(async ([active, imported]) => {
      if (active.ok) setTreatments(await active.json())
      if (imported.ok) setPrescriptions(await imported.json())
    }).catch(() => setError('Impossible de charger vos traitements.'))
  }, [apiBase, token])

  const add = async (event) => {
    event.preventDefault(); setError(''); setLoading(true)
    try {
      const payload = { ...form, prescription_id: form.prescription_id ? Number(form.prescription_id) : null }
      const response = await fetch(`${apiBase}/active-treatments`, { method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      const body = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(body.detail || 'Impossible d’ajouter ce traitement.')
      setTreatments(current => [body, ...current]); setForm(blank)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  const importItem = () => {
    if (!selectedImport) return
    const [prescriptionId, index] = selectedImport.split(':')
    const item = prescriptions.find(prescription => prescription.id === Number(prescriptionId))?.items[Number(index)]
    if (item) setForm({ name: item.name || '', active_ingredient: item.active_ingredient || '', dosage: item.dosage || '', frequency: item.frequency || '', start_date: '', end_date: '', notes: 'Importé depuis une ordonnance — à vérifier.', prescription_id: prescriptionId })
  }
  const changeStatus = async (id, status) => {
    const response = await fetch(`${apiBase}/active-treatments/${id}`, { method: 'PATCH', headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) })
    if (response.ok) {
      const updated = await response.json()
      setTreatments(current => status === 'stopped' ? current.filter(item => item.id !== id) : current.map(item => item.id === id ? updated : item))
    }
  }
  const remove = async (id) => {
    const response = await fetch(`${apiBase}/active-treatments/${id}`, { method: 'DELETE', headers })
    if (response.ok) setTreatments(current => current.filter(item => item.id !== id))
  }

  if (!token) return <section className="treatments-page"><p className="eyebrow">Traitements actifs</p><h2>Connectez-vous d’abord</h2><p className="profile-intro">Votre liste de traitements est personnelle. Ouvrez « Mon dossier » pour vous connecter.</p></section>
  return <section className="treatments-page">
    <p className="eyebrow">Suivi personnel</p><h2>Mes traitements actifs</h2><p className="profile-intro">Ajoutez uniquement les traitements que vous prenez actuellement. Cette liste alimentera les futures alertes de sécurité ; elle ne remplace pas votre ordonnance.</p>
    {prescriptions.some(prescription => prescription.items?.length) && <div className="profile-card import-treatment"><label>Préremplir depuis une ordonnance enregistrée<select value={selectedImport} onChange={event => setSelectedImport(event.target.value)}><option value="">Choisir un médicament détecté…</option>{prescriptions.flatMap(prescription => (prescription.items || []).map((item, index) => <option value={`${prescription.id}:${index}`} key={`${prescription.id}:${index}`}>{item.name} {item.dosage ? `— ${item.dosage}` : ''}</option>))}</select></label><button className="btn-secondary" onClick={importItem} disabled={!selectedImport}>Préremplir le formulaire</button></div>}
    <form className="profile-card treatment-form" onSubmit={add}>
      <div className="profile-grid"><label>Nom du médicament<input required value={form.name} onChange={e => setForm(current => ({ ...current, name: e.target.value }))} /></label><label>Substance active<input value={form.active_ingredient} onChange={e => setForm(current => ({ ...current, active_ingredient: e.target.value }))} /></label><label>Dosage<input value={form.dosage} placeholder="Ex. 500 mg" onChange={e => setForm(current => ({ ...current, dosage: e.target.value }))} /></label><label>Fréquence<input value={form.frequency} placeholder="Ex. matin et soir" onChange={e => setForm(current => ({ ...current, frequency: e.target.value }))} /></label><label>Date de début<input type="date" value={form.start_date} onChange={e => setForm(current => ({ ...current, start_date: e.target.value }))} /></label><label>Date de fin prévue<input type="date" value={form.end_date} onChange={e => setForm(current => ({ ...current, end_date: e.target.value }))} /></label></div>
      <label>Notes<textarea value={form.notes} onChange={e => setForm(current => ({ ...current, notes: e.target.value }))} placeholder="Ex. à prendre pendant le repas…" /></label>
      {error && <p className="profile-message error">{error}</p>}<button className="btn btn-primary" disabled={loading}>{loading ? 'Ajout…' : 'Ajouter à mes traitements actifs'}</button>
    </form>
    <section className="treatment-list"><h3>En cours ({treatments.length})</h3>{treatments.length === 0 ? <p className="catalogue-empty">Aucun traitement actif enregistré.</p> : treatments.map(treatment => <article key={treatment.id}><div><strong>{treatment.name}</strong>{treatment.active_ingredient && <p>{treatment.active_ingredient}</p>}<p>{[treatment.dosage, treatment.frequency].filter(Boolean).join(' · ') || 'Posologie non renseignée'}</p>{treatment.start_date && <small>Depuis le {new Date(`${treatment.start_date}T00:00:00`).toLocaleDateString('fr-FR')}{treatment.end_date ? ` · jusqu’au ${new Date(`${treatment.end_date}T00:00:00`).toLocaleDateString('fr-FR')}` : ''}</small>}{treatment.notes && <small>{treatment.notes}</small>}</div><div className="treatment-actions"><button onClick={() => changeStatus(treatment.id, 'stopped')}>Arrêter</button><button onClick={() => remove(treatment.id)}>Supprimer</button></div></article>)}</section>
  </section>
}
