import { useEffect, useState } from 'react'
import CompactPatientList from './CompactPatientList'
import AlertExplanation from './AlertExplanation'

function UserDashboard({ apiBase, user, onNavigate }) {
  const [data, setData] = useState({ profile: null, treatments: [], prescriptions: [], alerts: [] })
  const [error, setError] = useState('')
  const [checkStatus, setCheckStatus] = useState(null)
  const [dashboardState, setDashboardState] = useState('loading')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setDashboardState('loading'); setError(''); setCheckStatus(null)
    const headers = { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }
    const get = path => fetch(`${apiBase}/${path}`, { headers, signal: controller.signal }).then(response => {
      if (!response.ok) throw new Error('Chargement impossible')
      return response.json()
    })
    Promise.all([get('profile'), get('active-treatments'), get('prescriptions')]).then(async ([profile, treatments, prescriptions]) => {
      setData(current => ({ ...current, profile, treatments, prescriptions }))
      setDashboardState('ready')
      try {
        const response = await fetch(`${apiBase}/safety/check`, { method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' }, body: '{}', signal: controller.signal })
        if (!response.ok) throw new Error('Contrôle indisponible')
        const result = await response.json()
        setData(current => ({ ...current, alerts: result.alerts || [] }))
        setCheckStatus(result.check_status || 'incomplete')
      } catch (err) { if (err.name !== 'AbortError') setError('Vérification des alertes impossible : le service est momentanément indisponible.') }
    }).catch(err => { if (err.name !== 'AbortError') { setDashboardState('error'); setError('Impossible de charger les informations du tableau de bord.') } })
    return () => controller.abort()
  }, [apiBase, attempt])
  const { profile, treatments, prescriptions, alerts } = data
  const formatDate = value => value && /^\d{4}-\d{2}-\d{2}$/.test(value) ? value.split('-').reverse().join('/') : 'Non renseignée'
  if (dashboardState === 'loading') return <section className="user-dashboard patient-dashboard"><p role="status">Chargement de vos informations…</p></section>
  if (dashboardState === 'error') return <section className="user-dashboard patient-dashboard"><p className="profile-message error" role="alert">{error}</p><button className="btn btn-primary" onClick={() => setAttempt(value => value + 1)}>Réessayer</button></section>
  return <section className="user-dashboard patient-dashboard">
    <div className="patient-dashboard-head"><div><p className="patient-kicker">VOTRE ESPACE SANTÉ</p><h2>Bonjour {user?.full_name || ''} <span>✦</span></h2><p>Tout votre suivi de santé, au même endroit.</p></div><button className="patient-primary" onClick={() => onNavigate('analyze')}><span>＋</span> Identifier un médicament</button></div>
    {error && <p className="patient-dashboard-error" role="status">{error}</p>}
    {checkStatus && <div className="patient-dashboard-error" role="status"><strong>{checkStatus === 'impossible' ? 'Vérification impossible.' : 'Vérification incomplète.'}</strong> Les règles disponibles ne couvrent pas toutes les allergies et interactions. Consultez la rubrique Vigilance thérapeutique pour les détails.</div>}
    {alerts.length > 0 && <article className={`patient-alert ${alerts.some(alert => alert.severity === 'high') ? 'is-high' : ''}`}><span className="patient-alert-icon" aria-hidden="true">!</span><div><strong>{alerts.length} alerte{alerts.length > 1 ? 's' : ''} à consulter</strong><p>{alerts[0].title} : {alerts[0].message} {alerts[0].action}</p><details className="patient-alert-details"><summary>Pourquoi cette alerte ?</summary><AlertExplanation alert={alerts[0]} /></details>{alerts.length > 1 && <details className="patient-alert-details"><summary>Afficher les {alerts.length - 1} autres alertes</summary>{alerts.slice(1).map((alert, index) => <div key={`${alert.category}-${index}`}><p><strong>{alert.title} :</strong> {alert.message} {alert.action}</p><AlertExplanation alert={alert} /></div>)}</details>}<p>Vérification limitée : toutes les interactions et allergies ne sont pas couvertes. Demandez conseil à un médecin ou un pharmacien.</p></div><button onClick={() => onNavigate('health-safety')}>Voir les alertes →</button></article>}
    <div className="patient-overview"><section className="patient-card patient-treatments"><div className="patient-card-heading"><div><p className="patient-kicker">MON SUIVI</p><h3>Traitements actifs <span>{treatments.length}</span></h3></div><button onClick={() => onNavigate('treatments')}>Gérer <span>↗</span></button></div>{treatments.length ? <div className="patient-treatment-list">{treatments.slice(0, 5).map(item => <div className="patient-treatment" key={item.id}><span className="patient-pill" aria-hidden="true">✚</span><div><strong>{item.name}</strong><p>{[item.dosage, item.frequency].filter(Boolean).join(' · ') || 'Détails à compléter'}</p></div><span className="patient-status">Actif</span></div>)}{treatments.length > 5 && <button className="patient-more" onClick={() => onNavigate('treatments')}>Voir tous mes traitements →</button>}</div> : <div className="patient-empty"><span>✚</span><strong>Aucun traitement actif</strong><p>Ajoutez vos traitements pour mieux suivre votre santé.</p><button onClick={() => onNavigate('treatments')}>Ajouter un traitement →</button></div>}</section>
    <section className="patient-card patient-profile-card"><div className="patient-card-heading"><div><p className="patient-kicker">MES INFORMATIONS</p><h3>Mon dossier</h3></div><span className="patient-profile-icon" aria-hidden="true">♡</span></div><dl><div><dt>Date de naissance</dt><dd>{formatDate(profile?.birth_date)}</dd></div><div><dt>Allergies déclarées</dt><dd><CompactPatientList values={profile?.allergies} empty={profile?.allergy_status === 'none_known' ? 'Aucune allergie connue' : profile?.allergy_status === 'unknown' ? 'Je ne sais pas' : 'Non renseigné'} /></dd></div><div><dt>Maladies chroniques</dt><dd><CompactPatientList values={profile?.chronic_conditions} /></dd></div></dl><button className="patient-profile-link" onClick={() => onNavigate('profile')}>Mettre à jour mon dossier <span>→</span></button></section></div>
    <div className="patient-section-title"><div><p className="patient-kicker">À PORTÉE DE MAIN</p><h3>Accès rapides</h3></div></div><div className="patient-quick-actions"><button onClick={() => onNavigate('consultation-summary')}><span className="patient-action-icon mint">▤</span><strong>Préparer mon récapitulatif</strong><small>À imprimer pour votre consultation</small><b>→</b></button><button onClick={() => onNavigate('health-safety')}><span className="patient-action-icon blue">✧</span><strong>Vigilance thérapeutique</strong><small>Alertes liées à vos traitements</small><b>→</b></button><button onClick={() => onNavigate('prescriptions')}><span className="patient-action-icon violet">▧</span><strong>Mes ordonnances</strong><small>{prescriptions.length} ordonnance{prescriptions.length !== 1 ? 's' : ''} enregistrée{prescriptions.length !== 1 ? 's' : ''}</small><b>→</b></button></div>
    <p className="patient-dashboard-note"><span>ⓘ</span> PharmaVision-AI fournit des informations d’aide et ne remplace jamais un médecin ou un pharmacien.</p>
  </section>
}

export default UserDashboard
