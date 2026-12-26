import { useState } from 'react'
import DoctorPatients from './DoctorPatients'
import './DoctorWorkspace.css'

const sections = [
  ['dashboard', 'dashboard', 'Tableau de bord'], ['patients', 'patients', 'Patients'],
  ['appointments', 'calendar', 'Rendez-vous'], ['prescriptions', 'document', 'Ordonnances'],
  ['laboratory', 'laboratory', 'Laboratoire'], ['prediction', 'activity', 'Aide à la prédiction'],
]

const paths = {
  dashboard: <><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></>,
  patients: <><circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0 1 12 0v2M16 5a3 3 0 0 1 0 6m2 3a5 5 0 0 1 3 5v1"/></>,
  calendar: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18M8 14h.01M12 14h.01M16 14h.01"/></>,
  document: <><path d="M6 3h8l4 4v14H6zM14 3v5h5M9 12h6M9 16h6"/></>,
  laboratory: <><path d="M9 3h6M10 3v6l-6 9a2 2 0 0 0 2 3h12a2 2 0 0 0 2-3l-6-9V3M7 16h10"/></>,
  activity: <path d="M3 12h4l3-8 4 16 3-8h4"/>,
}
function Icon({ name }) { return <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg> }

export default function DoctorWorkspace({ user, apiBase, token, onLogout }) {
  const [page, setPage] = useState('dashboard')
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [createPatientOpen, setCreatePatientOpen] = useState(false)
  const label = sections.find(section => section[0] === page)?.[2]
  return <div className={`doctor-workspace ${sidebarCollapsed ? 'doctor-sidebar-collapsed' : ''}`}>
    <aside className="doctor-sidebar">
      <div className="doctor-brand"><div className="doctor-brand-name">PharmaVision<span> AI</span><small>ESPACE PROFESSIONNEL</small></div><button className="doctor-sidebar-toggle" onClick={() => setSidebarCollapsed(value => !value)} aria-expanded={!sidebarCollapsed} aria-label={sidebarCollapsed ? 'Agrandir le menu' : 'Réduire le menu'} title={sidebarCollapsed ? 'Agrandir le menu' : 'Réduire le menu'}>⋯</button></div>
      <div className="doctor-nav-label">MENU PRINCIPAL</div>
      <nav aria-label="Navigation médecin">{sections.map(([id, icon, title]) => <button key={id} className={page === id ? 'selected' : ''} aria-current={page === id ? 'page' : undefined} aria-label={title} title={title} onClick={() => setPage(id)}><Icon name={icon} /><span className="doctor-nav-text">{title}</span></button>)}</nav>
      <div className="doctor-account"><div className="doctor-account-info"><span className="doctor-avatar">{user.full_name.trim().charAt(0).toUpperCase()}</span><div><strong>{user.full_name}</strong><small>Médecin</small></div></div></div>
      <button className="doctor-bottom-logout" onClick={onLogout} title="Déconnexion"><span aria-hidden="true">↪</span><span className="doctor-logout-label">Déconnexion</span></button>
    </aside>
    <div className="doctor-main">
      <header className="doctor-topbar"><span>Espace médecin</span><span aria-hidden="true"> / </span><strong>{label}</strong><div className="doctor-topbar-account"><span className="doctor-status-dot" /> Espace professionnel</div></header>
      <main className="doctor-content">
        {page === 'dashboard' ? <>
          <div className="doctor-heading doctor-dashboard-heading"><div><p className="doctor-kicker">VOTRE ESPACE DE TRAVAIL</p><h1>Bonjour, {user.full_name}</h1><p>Espace médecin · {new Date().toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })}</p></div><div className="doctor-dashboard-actions"><button className="doctor-outline-button" onClick={() => setPage('appointments')}><Icon name="calendar" /> Voir l’agenda</button><button onClick={() => { setCreatePatientOpen(true); setPage('patients') }}>＋ &nbsp; Nouveau patient</button></div></div>
          <div className="doctor-dashboard-stats">{[['Dossiers actifs', 'Patients autorisés'], ['Rendez-vous du jour', 'Agenda'], ['Alertes à valider', 'Suivi des alertes'], ['Analyses en attente', 'Laboratoire']].map(([title, detail]) => <article key={title}><span>{title}</span><strong>—</strong><small>{detail} · indisponible</small></article>)}</div>
          <div className="doctor-dashboard-panels"><section className="doctor-card"><div className="doctor-card-heading"><div><h2>Consultations prévues aujourd’hui</h2><p>Les rendez-vous du jour en un coup d’œil.</p></div><button className="doctor-link" onClick={() => setPage('appointments')}>Ouvrir l’agenda →</button></div><div className="doctor-empty"><span className="doctor-empty-icon"><Icon name="calendar" /></span><strong>Agenda bientôt disponible</strong><p>Les consultations apparaîtront ici lorsque la gestion des rendez-vous sera activée.</p></div></section><section className="doctor-card"><div className="doctor-card-heading"><div><h2>Patients à risque signalés</h2><p>Alertes nécessitant une attention.</p></div><span className="doctor-badge">Bientôt disponible</span></div><div className="doctor-empty"><span className="doctor-empty-icon"><Icon name="activity" /></span><strong>Alertes non disponibles</strong><p>Les alertes apparaîtront ici après la mise en place de l’accès aux dossiers autorisés.</p></div></section></div>
        </> : page === 'prediction' ? <>
          <div className="doctor-heading"><div><p className="doctor-kicker">AIDE À LA DÉCISION</p><h1>Aide à la prédiction des risques</h1><p>Un espace de consultation des alertes à examiner par le médecin.</p></div><button disabled title="Fonctionnalité non disponible">Module indisponible</button></div>
          <div className="doctor-info"><span className="doctor-info-icon">i</span><div><strong>Outil en cours de préparation</strong><p>Aucune prédiction clinique ni alerte patient n’est actuellement disponible dans cet espace. La décision reste sous la responsabilité du médecin.</p></div></div>
          <div className="doctor-appointment-filters" aria-label="Sections d’aide à la prédiction"><button disabled>Alertes actives</button><button disabled>Règles</button><button disabled>Modèle statistique</button></div>
          <section className="doctor-card"><div className="doctor-card-heading"><div><h2>Alertes à examiner</h2><p>Facteurs, données manquantes et décisions médicales.</p></div><span className="doctor-badge">Bientôt disponible</span></div><div className="doctor-empty"><span className="doctor-empty-icon"><Icon name="activity" /></span><strong>Les alertes apparaîtront ici</strong><p>Cette fonctionnalité nécessite notamment l’accès autorisé aux dossiers et la mise en place des règles et du suivi des décisions.</p></div></section>
        </> : page === 'laboratory' ? <>
          <div className="doctor-heading"><div><p className="doctor-kicker">SUIVI DES EXAMENS</p><h1>Laboratoire &amp; examens</h1><p>Consultez les examens demandés et leurs résultats.</p></div><div className="doctor-patient-filters" aria-label="Filtres des examens"><button disabled>Toutes</button><button disabled>En attente</button><button disabled>Disponibles</button></div></div>
          <section className="doctor-card"><div className="doctor-table-wrap"><table className="doctor-laboratory-table"><thead><tr><th>Patient</th><th>Examen demandé</th><th>Priorité</th><th>Statut</th><th>Résultat</th><th>Action</th></tr></thead></table></div><div className="doctor-empty"><span className="doctor-empty-icon"><Icon name="laboratory" /></span><strong>Les examens apparaîtront ici</strong><p>La consultation des examens et le dépôt de résultats seront disponibles après leur mise en place et l’accès aux dossiers autorisés.</p><span className="doctor-badge">Bientôt disponible</span></div></section>
        </> : page === 'appointments' ? <>
          <div className="doctor-heading"><div><p className="doctor-kicker">ORGANISATION DU CABINET</p><h1>Agenda &amp; liste d’attente</h1><p>Retrouvez vos rendez-vous et gérez votre liste d’attente.</p></div><button disabled title="Fonctionnalité non disponible">＋ &nbsp; Nouveau rendez-vous</button></div>
          <div className="doctor-appointment-filters" aria-label="Filtre des rendez-vous"><button disabled>Tous les médecins</button><button disabled>Mes rendez-vous</button></div>
          <div className="doctor-appointment-layout"><section className="doctor-card"><div className="doctor-table-wrap"><table className="doctor-appointment-table"><thead><tr><th>Date &amp; heure</th><th>Patient</th><th>Médecin</th><th>Rappel</th><th>Statut</th></tr></thead></table></div><div className="doctor-empty"><span className="doctor-empty-icon"><Icon name="calendar" /></span><strong>Votre agenda sera disponible ici</strong><p>La planification et les rappels seront accessibles après leur mise en place.</p><span className="doctor-badge">Bientôt disponible</span></div></section>
          <section className="doctor-card doctor-waitlist"><div className="doctor-card-heading"><div><h2>Liste d’attente</h2><p>Patients en attente d’un créneau.</p></div><span className="doctor-badge">Bientôt disponible</span></div><div className="doctor-waitlist-form"><label>Patient<select disabled aria-label="Patient"><option>Sélectionner un patient</option></select></label><label>Motif<input disabled placeholder="Motif du rendez-vous" /></label><label>Priorité<select disabled><option>Normale</option></select></label><button disabled>Ajouter à la liste</button></div><p className="doctor-waitlist-note">La liste d’attente sera disponible une fois la gestion des patients et des rendez-vous activée.</p></section></div>
        </> : page === 'patients' ? <DoctorPatients apiBase={apiBase} token={token} user={user} createOpen={createPatientOpen} setCreateOpen={setCreatePatientOpen} /> : page === 'prescriptions' ? <>
          <div className="doctor-heading"><div><p className="doctor-kicker">ESPACE DE PRESCRIPTION</p><h1>Ordonnances &amp; sécurisation</h1><p>Consultez et gérez les ordonnances de vos patients autorisés.</p></div><button disabled title="Fonctionnalité non disponible">＋ &nbsp; Nouvelle ordonnance</button></div>
          <div className="doctor-info"><span className="doctor-info-icon">i</span><div><strong>Un espace pensé pour le suivi de vos patients</strong><p>L’accès aux dossiers patients et la création d’ordonnances sont en cours de mise en place.</p></div></div>
          <section className="doctor-card"><div className="doctor-card-heading"><div><h2>Historique des ordonnances</h2><p>Retrouvez ici les ordonnances de vos patients.</p></div><span className="doctor-badge">Bientôt disponible</span></div><div className="doctor-table-wrap"><table><thead><tr><th>Numéro</th><th>Patient</th><th>Date</th><th>Médicaments</th><th>Statut</th><th>Actions</th></tr></thead></table></div><div className="doctor-empty"><span className="doctor-empty-icon"><Icon name="document" /></span><strong>Vos ordonnances apparaîtront ici</strong><p>La consultation sera disponible après la mise en place des accès aux dossiers autorisés.</p></div></section>
        </> : <><div className="doctor-heading"><div><p className="doctor-kicker">ESPACE PROFESSIONNEL</p><h1>{label}</h1><p>Votre espace de travail médecin.</p></div></div><section className="doctor-card"><div className="doctor-empty"><span className="doctor-empty-icon"><Icon name={sections.find(section => section[0] === page)?.[1]} /></span><strong>{label}</strong><p>Cette rubrique est en cours de préparation.</p><span className="doctor-badge">Bientôt disponible</span></div></section></>}
      </main>
    </div>
  </div>
}
