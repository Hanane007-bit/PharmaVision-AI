import { useEffect, useState } from 'react'

export default function PrescriptionImport({ apiBase }) {
  const [token] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [text, setText] = useState('')
  const [image, setImage] = useState(null)
  const [items, setItems] = useState([])
  const [history, setHistory] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const authHeaders = { Authorization: `Bearer ${token}` }
  const message = async (response) => (await response.json().catch(() => ({}))).detail || 'Une erreur est survenue.'
  useEffect(() => {
    if (!token) return
    fetch(`${apiBase}/prescriptions`, { headers: { Authorization: `Bearer ${token}` } })
      .then(response => response.ok ? response.json() : [])
      .then(setHistory)
      .catch(() => setHistory([]))
  }, [apiBase, token])

  const importFile = (event) => {
    const file = event.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith('image/')) { setError('Pour le moment, importez une image JPG, PNG ou WEBP de l’ordonnance.'); return }
    const reader = new FileReader()
    reader.onload = () => setImage(reader.result)
    reader.readAsDataURL(file)
  }
  const analyze = async (event) => {
    event.preventDefault(); setError(''); setLoading(true)
    try {
      const response = await fetch(`${apiBase}/prescriptions/analyze`, {
        method: 'POST', headers: { ...authHeaders, 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, image }),
      })
      if (!response.ok) throw new Error(await message(response))
      const prescription = await response.json()
      setItems(prescription.items); setHistory(current => [prescription, ...current]); setText(prescription.source_text)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  const remove = async (id) => {
    const response = await fetch(`${apiBase}/prescriptions/${id}`, { method: 'DELETE', headers: authHeaders })
    if (response.ok) setHistory(current => current.filter(prescription => prescription.id !== id))
  }

  if (!token) return <section className="prescription-page"><p className="eyebrow">Ordonnances</p><h2>Connectez-vous d’abord</h2><p className="profile-intro">Votre ordonnance doit être rattachée à votre dossier personnel. Ouvrez « Mon dossier » pour créer un compte ou vous connecter.</p></section>
  return <section className="prescription-page">
    <p className="eyebrow">Ordonnances</p><h2>Importer et lire une ordonnance</h2>
    <p className="profile-intro">La lecture automatique peut faire des erreurs, surtout avec une écriture manuscrite. Vérifiez toujours le résultat avec l’ordonnance originale et votre pharmacien.</p>
    <form className="profile-card prescription-form" onSubmit={analyze}>
      <label>Texte de l’ordonnance <textarea value={text} onChange={event => setText(event.target.value)} placeholder="Collez ou saisissez le texte de l’ordonnance…" /></label>
      <div className="prescription-or">ou</div>
      <label className="upload-label">Photo de l’ordonnance<input type="file" accept="image/jpeg,image/png,image/webp" onChange={importFile} />{image ? '✓ Image prête à être lue' : 'Choisir une image'}</label>
      {error && <p className="profile-message error">{error}</p>}
      <button className="btn btn-primary" disabled={loading || (!text.trim() && !image)}>{loading ? 'Lecture en cours…' : 'Lire et enregistrer l’ordonnance'}</button>
    </form>
    {items.length > 0 && <section className="prescription-results"><h3>Médicaments détectés <span>à vérifier</span></h3>{items.map((item, index) => <article className="prescription-item" key={`${item.name}-${index}`}><div><strong>{item.name}</strong>{item.active_ingredient && <p>{item.active_ingredient}</p>}</div><div>{item.dosage && <p><b>Dosage :</b> {item.dosage}</p>}{item.frequency && <p><b>Fréquence :</b> {item.frequency}</p>}{item.duration && <p><b>Durée :</b> {item.duration}</p>}</div><small>Source : {item.source_line}</small></article>)}</section>}
    {history.length > 0 && <section className="prescription-history"><h3>Ordonnances enregistrées</h3>{history.map(prescription => <article key={prescription.id}><div><strong>{prescription.items?.length || 0} médicament(s) détecté(s)</strong><p>{prescription.created_at ? new Date(prescription.created_at).toLocaleDateString('fr-FR') : 'Import récent'} · {prescription.source_type === 'image' ? 'photo' : 'texte'}</p></div><button onClick={() => remove(prescription.id)}>Supprimer</button></article>)}</section>}
  </section>
}
