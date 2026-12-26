import { useState } from 'react'
import AlertExplanation from './AlertExplanation'

const labels = { allergy: 'Allergie', duplicate: 'Doublon', confusion: 'Confusion', interaction: 'Interaction' }

export default function SafetyAlerts({ apiBase }) {
  const [token] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [candidate, setCandidate] = useState({ name: '', active_ingredient: '' })
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const check = async (event) => {
    event.preventDefault(); setError(''); setResult(null); setLoading(true)
    try {
      const response = await fetch(`${apiBase}/safety/check`, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }, body: JSON.stringify(candidate) })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'Contrôle impossible.')
      setResult(data)
    } catch (err) { setError(`Vérification impossible : ${err.message}`) } finally { setLoading(false) }
  }
  if (!token) return <section className="alerts-page"><p className="eyebrow">Sécurité</p><h2>Connectez-vous d’abord</h2><p className="profile-intro">Les alertes utilisent vos allergies et traitements actifs. Ouvrez « Mon dossier » pour vous connecter.</p></section>
  return <section className="alerts-page">
    <p className="eyebrow">Sécurité médicamenteuse</p><h2>Consulter les alertes potentielles</h2><p className="profile-intro">Le contrôle utilise vos allergies déclarées et vos traitements actifs. Vous pouvez aussi ajouter un médicament à examiner.</p><div className="profile-notice"><strong>Vérification limitée :</strong> les interactions et allergies ne sont pas toutes couvertes. Demandez conseil à un médecin ou un pharmacien.</div>
    <form className="profile-card alert-form" onSubmit={check}>
      <div className="profile-grid"><label>Médicament à examiner <input disabled={loading} value={candidate.name} onChange={event => { setResult(null); setCandidate(current => ({ ...current, name: event.target.value })) }} placeholder="Facultatif — ex. Ibuprofène" /></label><label>Substance active <input disabled={loading} value={candidate.active_ingredient} onChange={event => { setResult(null); setCandidate(current => ({ ...current, active_ingredient: event.target.value })) }} placeholder="Facultatif — ex. ibuprofène" /></label></div>
      <button className="btn btn-primary" disabled={loading}>{loading ? 'Recherche…' : 'Rechercher les alertes disponibles'}</button>
    </form>
    {error && <p className="profile-message error">{error}</p>}
    {result && <section className="alert-results" aria-live="polite"><div className="alert-disclaimer"><strong>{result.check_status === 'impossible' ? 'Vérification impossible' : 'Vérification incomplète'}</strong><p>{result.disclaimer}</p><ul>{(result.missing_information || ['Les informations sur les limites sont indisponibles.']).map((item, index) => <li key={index}>{item}</li>)}</ul><p>Pour le médicament ajouté à cette recherche, la substance peut provenir de votre saisie et du catalogue ; vérifiez sa formulation avec un professionnel.</p></div><h3>Recherche limitée — {result.checked_treatments} médicament(s) pris en compte</h3>{result.alerts.length === 0 ? <div className="profile-notice">{result.checked_treatments === 0 ? 'Aucun médicament n’a été pris en compte. Aucune vérification médicamenteuse n’a été effectuée.' : 'Les règles disponibles n’ont généré aucune alerte. Cela ne permet pas de conclure à l’absence de risque ou d’interaction.'}</div> : result.alerts.map((alert, index) => <article className={`safety-alert ${alert.severity}`} key={`${alert.category}-${index}`}><div className="alert-title"><span>{labels[alert.category] || 'Alerte'}</span><strong>{alert.title}</strong></div><p>{alert.message}</p><AlertExplanation alert={alert} /><p className="alert-action">{alert.action}</p></article>)}</section>}
  </section>
}
