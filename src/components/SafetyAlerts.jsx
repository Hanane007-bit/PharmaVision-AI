import { useState } from 'react'

const labels = { allergy: 'Allergie', duplicate: 'Doublon', confusion: 'Confusion', interaction: 'Interaction' }

export default function SafetyAlerts({ apiBase }) {
  const [token] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [candidate, setCandidate] = useState({ name: '', active_ingredient: '' })
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const check = async (event) => {
    event.preventDefault(); setError(''); setLoading(true)
    try {
      const response = await fetch(`${apiBase}/safety/check`, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }, body: JSON.stringify(candidate) })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'Contrôle impossible.')
      setResult(data)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  if (!token) return <section className="alerts-page"><p className="eyebrow">Sécurité</p><h2>Connectez-vous d’abord</h2><p className="profile-intro">Les alertes utilisent vos allergies et traitements actifs. Ouvrez « Mon dossier » pour vous connecter.</p></section>
  return <section className="alerts-page">
    <p className="eyebrow">Sécurité médicamenteuse</p><h2>Vérifier mes alertes</h2><p className="profile-intro">Le contrôle prend en compte vos allergies déclarées et votre liste de traitements actifs. Vous pouvez aussi tester un médicament que vous envisagez de prendre.</p>
    <form className="profile-card alert-form" onSubmit={check}>
      <div className="profile-grid"><label>Médicament à vérifier <input value={candidate.name} onChange={event => setCandidate(current => ({ ...current, name: event.target.value }))} placeholder="Facultatif — ex. Ibuprofène" /></label><label>Substance active <input value={candidate.active_ingredient} onChange={event => setCandidate(current => ({ ...current, active_ingredient: event.target.value }))} placeholder="Facultatif — ex. ibuprofène" /></label></div>
      <button className="btn btn-primary" disabled={loading}>{loading ? 'Vérification…' : 'Vérifier les alertes'}</button>
    </form>
    {error && <p className="profile-message error">{error}</p>}
    {result && <section className="alert-results"><div className="alert-disclaimer">{result.disclaimer}</div><h3>Résultat — {result.checked_treatments} médicament(s) vérifié(s)</h3>{result.alerts.length === 0 ? <div className="alert-clear">Aucune alerte n’a été générée par les règles disponibles. Cela ne garantit pas l’absence de risque ou d’interaction.</div> : result.alerts.map((alert, index) => <article className={`safety-alert ${alert.severity}`} key={`${alert.category}-${index}`}><div className="alert-title"><span>{labels[alert.category] || 'Alerte'}</span><strong>{alert.title}</strong></div><p>{alert.message}</p><p><b>Médicaments :</b> {alert.medications.join(' · ')}</p><p className="alert-action">{alert.action}</p></article>)}</section>}
  </section>
}
