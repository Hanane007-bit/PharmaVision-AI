import { useEffect, useRef, useState } from 'react'

const types = { prescription: 'Médicament sur ordonnance', non_prescription: 'Médicament sans ordonnance', herbal: 'Plante ou produit à base de plantes', supplement: 'Complément alimentaire', other: 'Autre' }
const formatDate = value => {
  if (!value) return 'Non renseignée'
  const date = /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T00:00:00`) : new Date(value)
  return Number.isNaN(date.getTime()) ? 'Non disponible' : date.toLocaleDateString('fr-FR')
}
const allergyLabels = { unreported: 'Non renseigné', unknown: 'Je ne sais pas', none_known: 'Aucune allergie connue', declared: 'Allergies ou réactions suspectées déclarées' }

export default function ConsultationSummary({ apiBase, onNavigate }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)
  const [questions, setQuestions] = useState('')
  const summaryRef = useRef(null)

  useEffect(() => {
    const controller = new AbortController()
    const headers = { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }
    const load = async () => {
      setLoading(true); setError(''); setData(null)
      try {
        const responses = await Promise.all(['auth/me', 'profile', 'active-treatments', 'active-treatments/review'].map(path => fetch(`${apiBase}/${path}`, { headers, signal: controller.signal })))
        if (responses.some(response => !response.ok)) throw new Error('Les informations ne sont pas toutes disponibles.')
        const [user, profile, treatments, review] = await Promise.all(responses.map(response => response.json()))
        if (!controller.signal.aborted) setData({ user, profile, treatments, review, loadedAt: new Date() })
      } catch (err) {
        if (err.name !== 'AbortError') setError('Impossible de préparer le récapitulatif complet. Réessayez avant de l’imprimer.')
      } finally { if (!controller.signal.aborted) setLoading(false) }
    }
    load()
    return () => controller.abort()
  }, [apiBase, refresh])

  const print = () => {
    if (!summaryRef.current || !data || loading) return
    const popup = window.open('', '_blank')
    if (!popup) { setError('Autorisez les fenêtres contextuelles pour imprimer le récapitulatif.'); return }
    const doc = popup.document
    doc.title = 'Récapitulatif pour ma consultation'
    const style = doc.createElement('style')
    style.textContent = 'body{font:14px/1.5 Arial,sans-serif;color:#1c3435;margin:2cm} h1{font-size:22px} h2{font-size:17px;border-bottom:1px solid #aaa;padding-bottom:5px;margin-top:24px} h3{font-size:15px;margin-bottom:5px} p{margin:5px 0} li{margin:5px 0} .summary-note{border:1px solid #999;padding:10px} .summary-item{break-inside:avoid;border-bottom:1px solid #ddd;padding:8px 0} .summary-questions{white-space:pre-wrap;min-height:80px} .summary-date{font-size:12px;color:#555}'
    doc.head.appendChild(style)
    doc.body.appendChild(summaryRef.current.cloneNode(true))
    popup.focus(); popup.print()
  }

  const profile = data?.profile
  const allergyDetails = profile?.allergy_details?.length ? profile.allergy_details : (profile?.allergies || []).map(substance => ({ substance }))
  return <section className="consultation-summary-page">
    <p className="eyebrow">À partager avec un professionnel</p><h2>Récapitulatif de consultation</h2>
    <p className="profile-intro">Préparez une copie à présenter à votre médecin ou pharmacien. Les questions restent dans cette page le temps de votre visite ; elles ne sont pas enregistrées.</p>
    <label className="consultation-questions">Mes questions pour la consultation<textarea maxLength="2000" value={questions} onChange={event => setQuestions(event.target.value)} placeholder="Ex. Dois-je vérifier mes horaires de prise ?" /></label>
    <div className="consultation-summary-actions"><button type="button" className="btn btn-primary" disabled={!data || loading} onClick={print}>Imprimer ou enregistrer en PDF</button><button type="button" className="btn-secondary" disabled={loading} onClick={() => setRefresh(value => value + 1)}>Actualiser les données</button></div>
    {error && <p className="profile-message error" role="alert">{error}</p>}{loading && <p role="status">Chargement du récapitulatif…</p>}
    {data && <div ref={summaryRef} className="profile-card consultation-summary-preview">
      <h1>Récapitulatif pour ma consultation</h1><p className="summary-date">Informations chargées le {data.loadedAt.toLocaleString('fr-FR')} · Mise à jour du dossier : {profile.updated_at ? formatDate(profile.updated_at) : 'non disponible'}</p>
      <p className="summary-note">Informations déclarées par le patient, susceptibles d’être incomplètes ou erronées et à vérifier avec un professionnel de santé. Ce document ne remplace pas une ordonnance.</p>
      <section><h2>Identité</h2><p><strong>Nom :</strong> {data.user.full_name || 'Non renseigné'}</p><p><strong>Date de naissance :</strong> {formatDate(profile.birth_date)}</p></section>
      <section><h2>Allergies et réactions suspectées</h2><p><strong>Statut déclaré :</strong> {allergyLabels[profile.allergy_status] || 'Non renseigné'}</p>{allergyDetails.length > 0 && <ul>{allergyDetails.map((item, index) => <li key={index}><strong>{item.substance}</strong> — Réaction : {item.reaction || 'non renseignée'} ; date approximative : {item.approximate_date || 'non renseignée'}</li>)}</ul>}</section>
      <section><h2>Traitements et produits pris déclarés</h2><p className="summary-date">{data.review.reviewed_at ? `Liste relue par le patient le ${formatDate(data.review.reviewed_at)} ; aucune validation professionnelle n’est attestée.` : 'Liste non confirmée par le patient depuis sa dernière modification.'}</p>{data.treatments.length === 0 ? <p>Aucun traitement actif enregistré dans cette liste ; cela ne signifie pas nécessairement qu’aucun traitement n’est pris.</p> : data.treatments.map(item => <article className="summary-item" key={item.id}><h3>{item.name}</h3><p>Type : {types[item.treatment_type] || 'non renseigné'} · Substance active : {item.active_ingredient || 'non renseignée'}</p><p>Dosage : {item.dosage || 'non renseigné'} · Quantité par prise : {item.quantity || 'non renseignée'} · Fréquence : {item.frequency || 'non renseignée'} · Prise si besoin : {item.as_needed == null ? 'non renseigné' : item.as_needed ? 'oui' : 'non'} · Voie : {item.administration_route || 'non renseignée'}</p><p>Raison de prise : {item.reason || 'non renseignée'} · Début : {formatDate(item.start_date)} · Fin prévue : {formatDate(item.end_date)}</p>{item.notes && <p>Notes : {item.notes}</p>}<p className="summary-date">Dernière mise à jour de la fiche : {item.updated_at ? formatDate(item.updated_at) : 'non disponible'}</p></article>)}</section>
      {profile.current_treatments?.length > 0 && <section><h2>Anciennes informations à vérifier</h2><p>Ces éléments viennent de l’ancien champ libre du dossier. Ils ne sont pas inclus automatiquement dans la liste active ci-dessus et peuvent être dépassés ou en doublon.</p><ul>{profile.current_treatments.map((item, index) => <li key={index}>{item}</li>)}</ul></section>}
      <section><h2>Mes questions</h2><p className="summary-questions">{questions.trim() || '................................................................................\n\n................................................................................\n\n................................................................................'}</p></section>
    </div>}
    <div className="consultation-summary-links"><button type="button" onClick={() => onNavigate('profile')}>Mettre à jour mon dossier</button><button type="button" onClick={() => onNavigate('treatments')}>Mettre à jour mes traitements</button></div>
  </section>
}
