import { useEffect, useState } from 'react'
import AlertExplanation from './AlertExplanation'

const blank = { name: '', active_ingredient: '', dosage: '', quantity: '', frequency: '', administration_route: '', reason: '', treatment_type: '', as_needed: '', start_date: '', end_date: '', notes: '', prescription_id: '' }
const typeLabels = { prescription: 'Médicament sur ordonnance', non_prescription: 'Médicament sans ordonnance', herbal: 'Plante ou produit à base de plantes', supplement: 'Complément alimentaire', other: 'Autre' }

export default function ActiveTreatments({ apiBase }) {
  const [token] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [treatments, setTreatments] = useState([])
  const [listLoaded, setListLoaded] = useState(false)
  const [prescriptions, setPrescriptions] = useState([])
  const [form, setForm] = useState(blank)
  const [editingId, setEditingId] = useState(null)
  const [legacyTreatments, setLegacyTreatments] = useState([])
  const [stopped, setStopped] = useState(null)
  const [reviewedAt, setReviewedAt] = useState(null)
  const [selectedImport, setSelectedImport] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [allergyAlerts, setAllergyAlerts] = useState([])
  const [checkError, setCheckError] = useState('')
  const headers = { Authorization: `Bearer ${token}` }

  useEffect(() => {
    if (!token) return
    Promise.all([
      fetch(`${apiBase}/active-treatments`, { headers: { Authorization: `Bearer ${token}` } }),
      fetch(`${apiBase}/prescriptions`, { headers: { Authorization: `Bearer ${token}` } }),
      fetch(`${apiBase}/profile`, { headers: { Authorization: `Bearer ${token}` } }),
      fetch(`${apiBase}/active-treatments/review`, { headers: { Authorization: `Bearer ${token}` } }),
    ]).then(async ([active, imported, profile, review]) => {
      if (!active.ok || !imported.ok || !profile.ok || !review.ok) throw new Error('Chargement impossible')
      setTreatments(await active.json())
      setPrescriptions(await imported.json())
      setLegacyTreatments((await profile.json()).current_treatments || [])
      setReviewedAt((await review.json()).reviewed_at)
      setListLoaded(true)
    }).catch(() => setError('Impossible de charger vos traitements.'))
  }, [apiBase, token])

  useEffect(() => {
    setAllergyAlerts([])
    setCheckError('')
    if (!token || !form.name.trim()) return
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const response = await fetch(`${apiBase}/safety/check`, {
          method: 'POST', signal: controller.signal,
          headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
          body: JSON.stringify({ name: form.name.trim(), active_ingredient: form.active_ingredient.trim() }),
        })
        if (!response.ok) throw new Error('Contrôle indisponible')
        const result = await response.json()
        if (!controller.signal.aborted) setAllergyAlerts(result.alerts.filter(alert => alert.category === 'allergy' && alert.medications.includes(form.name.trim())))
      } catch (err) {
        if (err.name !== 'AbortError') setCheckError('La vérification des allergies est indisponible. Vérifiez avec un professionnel de santé.')
      }
    }, 500)
    return () => { clearTimeout(timer); controller.abort() }
  }, [apiBase, token, form.name, form.active_ingredient])

  const add = async (event) => {
    event.preventDefault()
    if (!editingId && form.prescription_id && !window.confirm('Confirmez-vous avoir comparé le nom, le dosage et la fréquence avec votre ordonnance originale et prendre ce traitement ? Cet ajout ne constitue pas un avis médical.')) return
    setError(''); setLoading(true)
    try {
      const payload = { ...form, treatment_type: form.treatment_type || null, as_needed: form.as_needed === '' ? null : form.as_needed === 'true', prescription_id: form.prescription_id ? Number(form.prescription_id) : null }
      const response = await fetch(`${apiBase}/active-treatments${editingId ? `/${editingId}` : ''}`, { method: editingId ? 'PUT' : 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify(payload) })
      const body = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(body.detail || 'Impossible d’ajouter ce traitement.')
      setTreatments(current => editingId ? current.map(item => item.id === editingId ? body : item) : [body, ...current]); setReviewedAt(null); setForm(blank); setEditingId(null)
      window.dispatchEvent(new Event('patient-data-updated'))
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  const importItem = () => {
    if (!selectedImport) return
    const [prescriptionId, index] = selectedImport.split(':')
    const item = prescriptions.find(prescription => prescription.id === Number(prescriptionId))?.items[Number(index)]
    if (item) { setEditingId(null); setForm({ ...blank, name: item.name || '', active_ingredient: item.active_ingredient || '', dosage: item.dosage || '', frequency: item.frequency || '', notes: 'Importé depuis une ordonnance — à vérifier.', prescription_id: prescriptionId }) }
  }
  const edit = treatment => { setEditingId(treatment.id); setForm(Object.fromEntries(Object.keys(blank).map(key => [key, key === 'as_needed' && treatment[key] != null ? String(treatment[key]) : (treatment[key] ?? '')]))); setError(''); window.scrollTo({ top: 0, behavior: 'smooth' }) }
  const loadHistory = async () => { try { const response = await fetch(`${apiBase}/active-treatments?include_stopped=true`, { headers }); if (!response.ok) throw new Error(); const entries = await response.json(); setStopped(entries.filter(item => item.status === 'stopped')) } catch { setError('Impossible de charger les traitements marqués comme arrêtés.') } }
  const confirmReview = async () => { if (!window.confirm('Confirmez-vous avoir relu cette liste selon les traitements et produits que vous prenez ? Cette confirmation ne remplace pas une vérification par un professionnel de santé.')) return; setLoading(true); try { const response = await fetch(`${apiBase}/active-treatments/review`, { method: 'POST', headers }); if (!response.ok) throw new Error(); setReviewedAt((await response.json()).reviewed_at); setError('') } catch { setError('Impossible d’enregistrer la revue de votre liste.') } finally { setLoading(false) } }
  const printTreatments = () => {
    const popup = window.open('', '_blank')
    if (!popup) { setError('Autorisez les fenêtres contextuelles pour imprimer la liste.'); return }
    const doc = popup.document
    doc.title = 'Mes traitements et produits pris'
    const append = (parent, tag, value) => { const node = doc.createElement(tag); node.textContent = value; parent.appendChild(node); return node }
    append(doc.body, 'h1', 'Mes traitements et produits pris')
    append(doc.body, 'p', `Liste déclarée par le patient, imprimée le ${new Date().toLocaleString('fr-FR')}. À vérifier avec un professionnel de santé.`)
    append(doc.body, 'p', reviewedAt ? `Liste relue par le patient le ${new Date(reviewedAt).toLocaleString('fr-FR')}.` : 'Liste non confirmée depuis sa dernière modification.')
    if (!treatments.length) append(doc.body, 'p', 'Aucun traitement actif enregistré dans cette liste.')
    treatments.forEach(item => {
      const section = doc.createElement('section'); doc.body.appendChild(section)
      append(section, 'h2', item.name)
      const details = [['Type', typeLabels[item.treatment_type]], ['Substance active', item.active_ingredient], ['Dosage', item.dosage], ['Quantité par prise', item.quantity], ['Fréquence', item.frequency], ['Prise si besoin', item.as_needed == null ? 'Non renseigné' : item.as_needed ? 'Oui' : 'Non'], ['Voie d’administration', item.administration_route], ['Raison de prise', item.reason], ['Date de début', item.start_date], ['Date de fin prévue', item.end_date], ['Notes', item.notes], ['Dernière mise à jour', item.updated_at ? new Date(item.updated_at).toLocaleString('fr-FR') : 'Non disponible']]
      details.filter(([, value]) => value).forEach(([label, value]) => append(section, 'p', `${label} : ${value}`))
    })
    if (legacyTreatments.length) append(doc.body, 'p', 'Attention : des anciennes informations saisies dans le dossier ne figurent pas dans cette liste. Vérifiez-les dans l’application.')
    popup.focus(); popup.print()
  }
  const changeStatus = async (id, status) => {
    if (status === 'stopped' && !window.confirm('Marquer ce traitement comme arrêté met uniquement à jour votre liste dans l’application. Cela ne constitue pas un avis médical. Ne modifiez pas votre traitement sans consulter un professionnel de santé. Continuer ?')) return
    const response = await fetch(`${apiBase}/active-treatments/${id}`, { method: 'PATCH', headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) })
    if (response.ok) {
      const updated = await response.json()
      window.dispatchEvent(new Event('patient-data-updated'))
      setTreatments(current => status === 'stopped' ? current.filter(item => item.id !== id) : current.map(item => item.id === id ? updated : item))
      setReviewedAt(null)
      if (status === 'stopped') setStopped(current => current === null ? null : [updated, ...current])
    }
  }
  const remove = async (id) => {
    const response = await fetch(`${apiBase}/active-treatments/${id}`, { method: 'DELETE', headers })
    if (response.ok) { setTreatments(current => current.filter(item => item.id !== id)); setReviewedAt(null); window.dispatchEvent(new Event('patient-data-updated')) }
  }

  if (!token) return <section className="treatments-page"><p className="eyebrow">Traitements actifs</p><h2>Connectez-vous d’abord</h2><p className="profile-intro">Votre liste de traitements est personnelle. Ouvrez « Mon dossier » pour vous connecter.</p></section>
  return <section className="treatments-page">
    <p className="eyebrow">Suivi personnel</p><h2>Mes traitements et produits pris</h2><p className="profile-intro">Notez ce que vous prenez actuellement, y compris les médicaments sans ordonnance, plantes et compléments. Partagez cette liste avec votre médecin ou pharmacien ; elle ne remplace pas une ordonnance.</p>
    <button type="button" className="btn-secondary treatment-print" disabled={!listLoaded} onClick={printTreatments}>Imprimer ou enregistrer en PDF</button>
    <div className="profile-notice"><p>{reviewedAt ? `Liste relue par vous le ${new Date(reviewedAt).toLocaleString('fr-FR')}.` : 'Liste non confirmée depuis sa dernière modification.'} Cette confirmation est déclarative et ne remplace pas une vérification par un professionnel.</p><button type="button" className="btn-secondary treatment-print" disabled={!listLoaded || loading || editingId !== null} onClick={confirmReview}>Confirmer que j’ai relu ma liste</button></div>
    {legacyTreatments.length > 0 && <div className="profile-notice"><strong>Anciennes informations saisies dans votre dossier</strong><p>Ces éléments sont conservés mais ne figurent pas automatiquement dans votre liste et ne sont pas pris en compte dans les alertes. Vérifiez-les et ajoutez ceux que vous prenez encore ; évitez les doublons.</p><ul>{legacyTreatments.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}
    {prescriptions.some(prescription => prescription.items?.length) && <div className="profile-card import-treatment"><label>Préremplir depuis une ordonnance enregistrée<select value={selectedImport} onChange={event => setSelectedImport(event.target.value)}><option value="">Choisir un médicament détecté…</option>{prescriptions.flatMap(prescription => (prescription.items || []).map((item, index) => <option value={`${prescription.id}:${index}`} key={`${prescription.id}:${index}`}>{item.name} {item.dosage ? `— ${item.dosage}` : ''}</option>))}</select></label><button className="btn-secondary" onClick={importItem} disabled={!selectedImport}>Préremplir le formulaire</button></div>}
    {form.prescription_id && !editingId && <div className="profile-notice"><strong>Ordonnance à vérifier :</strong> comparez et corrigez les champs ci-dessous avec l’ordonnance originale avant d’ajouter ce traitement. Pour revoir le texte source, ouvrez la rubrique Ordonnances.</div>}
    <form className="profile-card treatment-form" onSubmit={add}>
      <h3>{editingId ? 'Modifier la fiche' : 'Ajouter un traitement ou produit'}</h3>
      <label>Pris si besoin ?<select value={form.as_needed} onChange={e => setForm(current => ({ ...current, as_needed: e.target.value }))}><option value="">Non renseigné</option><option value="true">Oui</option><option value="false">Non</option></select></label>
      <div className="profile-grid"><label>Nom du médicament ou produit<input required maxLength="255" value={form.name} onChange={e => setForm(current => ({ ...current, name: e.target.value }))} /></label><label>Type<select value={form.treatment_type} onChange={e => setForm(current => ({ ...current, treatment_type: e.target.value }))}><option value="">Non renseigné</option>{Object.entries(typeLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label><label>Substance active, si connue<input maxLength="255" value={form.active_ingredient} onChange={e => setForm(current => ({ ...current, active_ingredient: e.target.value }))} /></label><label>Dosage<input maxLength="120" value={form.dosage} placeholder="Ex. 500 mg par comprimé" onChange={e => setForm(current => ({ ...current, dosage: e.target.value }))} /></label><label>Quantité par prise<input maxLength="120" value={form.quantity} placeholder="Ex. 1 comprimé" onChange={e => setForm(current => ({ ...current, quantity: e.target.value }))} /></label><label>Fréquence<input maxLength="180" value={form.frequency} placeholder="Ex. matin et soir" onChange={e => setForm(current => ({ ...current, frequency: e.target.value }))} /></label><label>Voie d’administration<input maxLength="120" value={form.administration_route} placeholder="Ex. orale, cutanée" onChange={e => setForm(current => ({ ...current, administration_route: e.target.value }))} /></label><label>Raison de prise (facultatif)<input maxLength="500" value={form.reason} onChange={e => setForm(current => ({ ...current, reason: e.target.value }))} /></label><label>Date de début<input type="date" value={form.start_date} onChange={e => setForm(current => ({ ...current, start_date: e.target.value }))} /></label><label>Date de fin prévue<input type="date" value={form.end_date} onChange={e => setForm(current => ({ ...current, end_date: e.target.value }))} /></label></div>
      <label>Notes<textarea value={form.notes} onChange={e => setForm(current => ({ ...current, notes: e.target.value }))} placeholder="Ex. à prendre pendant le repas…" /></label>
      <div aria-live="polite">{allergyAlerts.map((alert, index) => <div className="profile-message error" key={index}><strong>⚠️ {alert.title}</strong><p>{alert.message}</p><AlertExplanation alert={alert} /><p>{alert.action}</p></div>)}{checkError && <p className="profile-message error">Vérification impossible : {checkError}</p>}</div>
      <p className="profile-intro"><strong>Vérification limitée :</strong> les interactions et allergies ne sont pas toutes couvertes. Elle dépend des informations renseignées ; une absence d’alerte ne garantit pas l’absence de risque. Demandez conseil à un médecin ou un pharmacien.</p>
      {error && <p className="profile-message error">{error}</p>}<button className="btn btn-primary" disabled={loading}>{loading ? 'Enregistrement…' : editingId ? 'Enregistrer les modifications' : 'Ajouter à ma liste'}</button>{editingId && <button type="button" className="btn-secondary" onClick={() => { setEditingId(null); setForm(blank) }}>Annuler la modification</button>}
    </form>
    <section className="treatment-list"><h3>En cours{listLoaded ? ` (${treatments.length})` : ''}</h3>{!listLoaded ? <p className="catalogue-empty">La liste n’est pas disponible.</p> : treatments.length === 0 ? <p className="catalogue-empty">Aucun traitement actif enregistré.</p> : treatments.map(treatment => <article key={treatment.id}><div><strong>{treatment.name}</strong><p>{typeLabels[treatment.treatment_type] || 'Type non renseigné'}</p>{treatment.active_ingredient && <p>Substance active : {treatment.active_ingredient}</p>}<p>{[treatment.dosage, treatment.quantity, treatment.frequency, treatment.administration_route].filter(Boolean).join(' · ') || 'Informations de prise non renseignées'}</p>{treatment.as_needed != null && <p>Prise si besoin : {treatment.as_needed ? 'oui' : 'non'}</p>}{treatment.reason && <p>Raison de prise : {treatment.reason}</p>}{treatment.start_date && <small>Depuis le {new Date(`${treatment.start_date}T00:00:00`).toLocaleDateString('fr-FR')}{treatment.end_date ? ` · jusqu’au ${new Date(`${treatment.end_date}T00:00:00`).toLocaleDateString('fr-FR')}` : ''}</small>}{treatment.notes && <small>{treatment.notes}</small>}<small>{treatment.updated_at ? `Dernière mise à jour : ${new Date(treatment.updated_at).toLocaleString('fr-FR')}` : 'Date de mise à jour non disponible'}</small></div><div className="treatment-actions"><button onClick={() => edit(treatment)}>Modifier</button><button onClick={() => changeStatus(treatment.id, 'stopped')}>Marquer comme arrêté</button><button onClick={() => remove(treatment.id)}>Supprimer</button></div></article>)}</section>
    <section className="treatment-list"><h3>Historique déclaré</h3><p className="profile-intro">Les éléments ci-dessous sont des mises à jour de votre liste, pas des recommandations d’arrêt.</p><button className="btn-secondary treatment-print" type="button" onClick={loadHistory}>Afficher les traitements marqués comme arrêtés</button>{stopped && (stopped.length ? stopped.map(item => <article key={item.id}><div><strong>{item.name}</strong><p>{[item.dosage, item.frequency].filter(Boolean).join(' · ') || 'Informations de prise non renseignées'}</p><small>{item.updated_at ? `Mis à jour le ${new Date(item.updated_at).toLocaleString('fr-FR')}` : 'Date de mise à jour non disponible'}</small></div></article>) : <p>Aucun traitement marqué comme arrêté.</p>)}</section>
  </section>
}
