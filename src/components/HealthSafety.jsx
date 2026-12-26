import { useState } from 'react'
import SafetyAlerts from './SafetyAlerts'
import PersonalizedPrevention from './PersonalizedPrevention'

function HealthSafety({ apiBase, onNavigate }) {
  const [tab, setTab] = useState('alerts')
  return <section className="health-safety-page">
    <p className="eyebrow">Suivi personnel</p><h2>Vigilance thérapeutique</h2><p className="profile-intro">Consultez vos alertes médicamenteuses et vos repères de prévention.</p>
    <nav className="health-safety-tabs" aria-label="Sections de vigilance thérapeutique"><button className={tab === 'alerts' ? 'active' : ''} onClick={() => setTab('alerts')}>Alertes</button><button className={tab === 'consultation' ? 'active' : ''} onClick={() => setTab('consultation')}>Préparer ma consultation</button></nav>
    {tab === 'alerts' ? <SafetyAlerts apiBase={apiBase} /> : <PersonalizedPrevention apiBase={apiBase} onProfile={() => onNavigate('profile')} />}
  </section>
}

export default HealthSafety
