import { useState } from 'react'
import SafetyAlerts from './SafetyAlerts'
import PreventionAdvice from './PreventionAdvice'
import PersonalizedPrevention from './PersonalizedPrevention'

function HealthSafety({ apiBase, onNavigate }) {
  const [tab, setTab] = useState('alerts')
  return <section className="health-safety-page">
    <p className="eyebrow">Suivi personnel</p><h2>Santé et sécurité</h2><p className="profile-intro">Consultez vos alertes médicamenteuses et vos repères de prévention.</p>
    <nav className="health-safety-tabs" aria-label="Sections santé et sécurité"><button className={tab === 'alerts' ? 'active' : ''} onClick={() => setTab('alerts')}>Alertes</button><button className={tab === 'prevention' ? 'active' : ''} onClick={() => setTab('prevention')}>Prévention</button><button className={tab === 'personalized' ? 'active' : ''} onClick={() => setTab('personalized')}>Mes repères santé</button></nav>
    {tab === 'alerts' ? <SafetyAlerts apiBase={apiBase} /> : tab === 'prevention' ? <PreventionAdvice apiBase={apiBase} /> : <PersonalizedPrevention apiBase={apiBase} onProfile={() => onNavigate('profile')} />}
  </section>
}

export default HealthSafety
