import { useEffect, useState } from 'react'

const fields = [['name', 'Nom du médicament'], ['active_ingredient', 'Substance active'], ['dosage', 'Dosage'], ['frequency', 'Fréquence'], ['duration', 'Durée']]

export default function PrescriptionImport({ apiBase }) {
  const [token] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [text, setText] = useState('')
  const [image, setImage] = useState(null)
  const [fileKey, setFileKey] = useState(0)
  const [prescriptionDate, setPrescriptionDate] = useState('')
  const [prescriber, setPrescriber] = useState('')
  const [selected, setSelected] = useState(null)
  const [drafts, setDrafts] = useState([])
  const [confirmed, setConfirmed] = useState({})
  const [transferred, setTransferred] = useState({})
  const [history, setHistory] = useState([])
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const authHeaders = { Authorization: `Bearer ${token}` }
  const getMessage = async response => { const body = await response.json().catch(() => ({})); return typeof body.detail === 'string' ? body.detail : 'Une erreur est survenue.' }

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()
    fetch(`${apiBase}/prescriptions`, { headers: { Authorization: `Bearer ${token}` }, signal: controller.signal })
      .then(response => { if (!response.ok) throw new Error(); return response.json() })
      .then(setHistory)
      .catch(err => { if (err.name !== 'AbortError') setError('Impossible de charger les ordonnances enregistrées.') })
    return () => controller.abort()
  }, [apiBase, token])

  const openReview = prescription => {
    setSelected(prescription)
    setDrafts((prescription.items || []).map(item => ({ ...item })))
    setConfirmed({}); setTransferred({}); setNotice(''); setError('')
  }
  const importFile = event => {
    const file = event.target.files?.[0]
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) { setError('Importez une image JPG, PNG ou WEBP.'); return }
    const reader = new FileReader()
    reader.onload = () => { setImage(reader.result); setError('') }
    reader.onerror = () => setError('Impossible de lire cette image.')
    reader.readAsDataURL(file)
  }
  const analyze = async event => {
    event.preventDefault(); setError(''); setNotice(''); setLoading(true)
    try {
      const response = await fetch(`${apiBase}/prescriptions/analyze`, { method: 'POST', headers: { ...authHeaders, 'Content-Type': 'application/json' }, body: JSON.stringify({ text: image ? null : text, image, prescription_date: prescriptionDate || null, prescriber: prescriber.trim() || null }) })
      if (!response.ok) throw new Error(image ? 'La lecture de la photo est indisponible ou a échoué. Réessayez avec une image lisible ou saisissez le texte.' : await getMessage(response))
      const prescription = await response.json()
      setHistory(current => [prescription, ...current]); openReview(prescription)
      setText(''); setImage(null); setFileKey(value => value + 1); setPrescriptionDate(''); setPrescriber('')
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  const updateDraft = (index, field, value) => {
    setDrafts(current => current.map((item, i) => i === index ? { ...item, [field]: value } : item))
    setConfirmed(current => ({ ...current, [index]: false }))
    setNotice('')
  }
  const saveCorrection = async index => {
    const item = drafts[index]
    if (!item.name?.trim() || item.name.trim().length < 2) throw new Error('Indiquez un nom de médicament d’au moins deux caractères.')
    const body = Object.fromEntries(fields.map(([key]) => [key, item[key]?.trim() || (key === 'name' ? '' : null)]))
    const response = await fetch(`${apiBase}/prescriptions/${selected.id}/items/${index}`, { method: 'PUT', headers: { ...authHeaders, 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    if (!response.ok) throw new Error(await getMessage(response))
    const updated = await response.json()
    setSelected(updated); setHistory(current => current.map(entry => entry.id === updated.id ? updated : entry))
    return updated.items[index]
  }
  const save = async index => {
    setError(''); setNotice(''); setLoading(true)
    try { await saveCorrection(index); setNotice('Correction enregistrée. Vérifiez-la avec l’ordonnance originale.') } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  const transfer = async index => {
    if (!confirmed[index] || transferred[index]) return
    if (!window.confirm('Ajouter cet élément à vos traitements déclarés ? Vérifiez le nom, le dosage et la fréquence avec l’ordonnance originale. Cet ajout ne constitue pas un avis médical et peut créer un doublon.')) return
    setError(''); setNotice(''); setLoading(true)
    try {
      const item = await saveCorrection(index)
      const currentResponse = await fetch(`${apiBase}/active-treatments`, { headers: authHeaders })
      if (!currentResponse.ok) throw new Error('Impossible de vérifier les traitements déjà enregistrés. Réessayez avant le transfert.')
      const currentTreatments = await currentResponse.json()
      const normalize = value => (value || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').trim().toLowerCase()
      const matches = currentTreatments.filter(treatment => normalize(treatment.name) === normalize(item.name) || (item.active_ingredient && normalize(treatment.active_ingredient) === normalize(item.active_ingredient)))
      if (matches.length && !window.confirm(`Un traitement ayant le même nom ou la même substance est déjà présent : ${matches.map(entry => entry.name).join(', ')}. Vérifiez s’il s’agit d’un doublon. Ajouter quand même ?`)) return
      const response = await fetch(`${apiBase}/active-treatments`, { method: 'POST', headers: { ...authHeaders, 'Content-Type': 'application/json' }, body: JSON.stringify({ name: item.name, active_ingredient: item.active_ingredient, dosage: item.dosage, frequency: item.frequency, treatment_type: 'prescription', prescription_id: selected.id, notes: [item.duration ? `Durée indiquée : ${item.duration}` : '', 'Élément vérifié par le patient à partir d’une ordonnance.'].filter(Boolean).join(' · ') }) })
      if (!response.ok) throw new Error(await getMessage(response))
      setTransferred(current => ({ ...current, [index]: true })); setNotice(`${item.name} a été ajouté à vos traitements déclarés.`)
      window.dispatchEvent(new Event('patient-data-updated'))
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  const remove = async id => {
    if (!window.confirm('Supprimer cette ordonnance et son texte enregistré ? Les traitements déjà ajoutés resteront dans votre liste.')) return
    setError(''); setLoading(true)
    try {
      const response = await fetch(`${apiBase}/prescriptions/${id}`, { method: 'DELETE', headers: authHeaders })
      if (!response.ok) throw new Error(await getMessage(response))
      setHistory(current => current.filter(prescription => prescription.id !== id))
      if (selected?.id === id) { setSelected(null); setDrafts([]) }
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }

  if (!token) return <section className="prescription-page"><h2>Connectez-vous d’abord</h2></section>
  return <section className="prescription-page">
    <p className="eyebrow">Ordonnances</p><h2>Importer et relire une ordonnance</h2>
    <p className="profile-intro">La lecture automatique peut faire des erreurs. Comparez chaque élément à l’ordonnance originale et demandez conseil à un professionnel en cas de doute.</p>
    <div className="profile-notice"><strong>Photo non archivée :</strong> seule la transcription extraite est enregistrée. La photo est envoyée à un service externe pour être lue ; conservez votre ordonnance originale.</div>
    <form className="profile-card prescription-form" onSubmit={analyze}>
      <label>Texte de l’ordonnance<textarea disabled={loading} value={text} onChange={event => setText(event.target.value)} placeholder="Collez ou saisissez le texte de l’ordonnance…" /></label>
      <div className="prescription-or">ou</div><label className="upload-label">Photo de l’ordonnance<input disabled={loading} key={fileKey} type="file" accept="image/jpeg,image/png,image/webp" onChange={importFile} />{image ? '✓ Image sélectionnée' : 'Choisir une image'}</label>
      {image && <p>La photo sera lue à la place du texte saisi. <button disabled={loading} type="button" className="prescription-text-button" onClick={() => { setImage(null); setFileKey(value => value + 1) }}>Retirer la photo</button></p>}
      <div className="profile-grid"><label>Date de l’ordonnance (facultatif)<input disabled={loading} type="date" value={prescriptionDate} onChange={event => setPrescriptionDate(event.target.value)} /></label><label>Prescripteur (facultatif)<input disabled={loading} maxLength="255" value={prescriber} onChange={event => setPrescriber(event.target.value)} /></label></div>
      <button className="btn btn-primary" disabled={loading || (!text.trim() && !image)}>{loading ? 'Patientez…' : 'Lire et enregistrer le texte'}</button>
    </form>
    {error && <p className="profile-message error" role="alert">{error}</p>}{notice && <p className="profile-message success" role="status">{notice}</p>}
    {selected && <section className="prescription-results"><h3>Relire l’ordonnance <span>à vérifier</span></h3><p className="profile-intro">{selected.prescription_date ? `Date déclarée : ${selected.prescription_date.split('-').reverse().join('/')}` : 'Date non renseignée'} · {selected.prescriber ? `Prescripteur : ${selected.prescriber}` : 'Prescripteur non renseigné'}</p><div className="profile-notice">Certains médicaments ou certaines lignes peuvent ne pas avoir été reconnus. Comparez toute la transcription à l’ordonnance originale ; ajoutez manuellement les éléments manquants dans Traitements.</div><details className="profile-card prescription-source" open><summary>Transcription enregistrée à comparer</summary><pre>{selected.source_text}</pre></details>
      {drafts.length === 0 ? <p>Aucun médicament détecté. Consultez le texte et l’ordonnance originale.</p> : drafts.map((item, index) => <article className="prescription-item prescription-review" key={`${selected.id}-${index}`}><div className="prescription-source-line"><strong>Texte source détecté</strong><p>{item.source_line || 'Ligne source indisponible'}</p><small>Comparez aussi avec l’ordonnance originale.</small></div><div className="prescription-correction"><strong>Informations à corriger</strong>{fields.map(([key, label]) => <label key={key}>{label}{key !== 'name' && ' (si connu)'}<input disabled={loading} value={item[key] || ''} maxLength={key === 'name' || key === 'active_ingredient' ? 255 : key === 'dosage' ? 120 : 180} onChange={event => updateDraft(index, key, event.target.value)} /></label>)}</div><div className="prescription-review-actions"><button type="button" className="btn-secondary" disabled={loading} onClick={() => save(index)}>Enregistrer la correction</button><label><input type="checkbox" checked={!!confirmed[index]} disabled={loading || !!transferred[index]} onChange={event => setConfirmed(current => ({ ...current, [index]: event.target.checked }))} /> J’ai comparé ces informations avec l’ordonnance originale et confirme prendre ce traitement.</label><button type="button" className="btn btn-primary" disabled={loading || !confirmed[index] || !!transferred[index]} onClick={() => transfer(index)}>{transferred[index] ? 'Ajouté à mes traitements' : 'Ajouter à mes traitements'}</button></div></article>)}
    </section>}
    {history.length > 0 && <section className="prescription-history"><h3>Transcriptions enregistrées</h3>{history.map(prescription => <article key={prescription.id}><div><strong>{prescription.items?.length || 0} médicament(s) détecté(s)</strong><p>{prescription.prescription_date ? `Ordonnance du ${prescription.prescription_date.split('-').reverse().join('/')}` : 'Date de l’ordonnance non renseignée'}{prescription.prescriber ? ` · ${prescription.prescriber}` : ''} · {prescription.source_type === 'image' ? 'texte extrait d’une photo non conservée' : 'texte saisi'}</p></div><div className="prescription-history-actions"><button type="button" disabled={loading} onClick={() => openReview(prescription)}>Relire</button><button type="button" disabled={loading} onClick={() => remove(prescription.id)}>Supprimer</button></div></article>)}</section>}
  </section>
}
