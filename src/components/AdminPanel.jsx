import { useCallback, useEffect, useState } from 'react'

const headers = () => ({ Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` })

function AdminPanel({ apiBase, currentUser }) {
  const [dashboard, setDashboard] = useState(null)
  const [users, setUsers] = useState([])
  const [activity, setActivity] = useState([])
  const [system, setSystem] = useState(null)
  const [userSearch, setUserSearch] = useState('')
  const [userOffset, setUserOffset] = useState(0)
  const [userTotal, setUserTotal] = useState(0)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const endpoints = ['dashboard', `users?limit=10&offset=${userOffset}&search=${encodeURIComponent(userSearch)}`, 'activity', 'system-status']
      const responses = await Promise.all(endpoints.map(path => fetch(`${apiBase}/admin/${path}`, { headers: headers() })))
      if (responses.some(response => !response.ok)) throw new Error('Impossible de charger les données d’administration.')
      const [nextDashboard, nextUsers, nextActivity, nextSystem] = await Promise.all(responses.map(response => response.json()))
      setDashboard(nextDashboard); setUsers(nextUsers.items); setUserTotal(nextUsers.total); setActivity(nextActivity); setSystem(nextSystem)
    } catch (error) { setMessage(error.message) } finally { setLoading(false) }
  }, [apiBase, userOffset, userSearch])

  useEffect(() => { load() }, [load])

  const updateUser = async (user, changes) => {
    setMessage('')
    try {
      const response = await fetch(`${apiBase}/admin/users/${user.id}`, {
        method: 'PATCH', headers: { ...headers(), 'Content-Type': 'application/json' }, body: JSON.stringify(changes),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Modification impossible.')
      setUsers(current => current.map(item => item.id === data.id ? data : item))
      setMessage('Compte mis à jour.')
      load()
    } catch (error) { setMessage(error.message) }
  }

  const resetPassword = async user => {
    const password = window.prompt(`Nouveau mot de passe pour ${user.email} (8 caractères minimum) :`)
    if (!password) return
    try {
      const response = await fetch(`${apiBase}/admin/users/${user.id}/reset-password`, { method: 'POST', headers: { ...headers(), 'Content-Type': 'application/json' }, body: JSON.stringify({ password }) })
      if (!response.ok) { const data = await response.json(); throw new Error(data.detail || 'Réinitialisation impossible.') }
      setMessage('Mot de passe réinitialisé.')
      load()
    } catch (error) { setMessage(error.message) }
  }

  const deleteUser = async user => {
    if (!window.confirm(`Supprimer définitivement le compte ${user.email} et ses données associées ?`)) return
    try {
      const response = await fetch(`${apiBase}/admin/users/${user.id}`, { method: 'DELETE', headers: headers() })
      if (!response.ok) { const data = await response.json(); throw new Error(data.detail || 'Suppression impossible.') }
      setMessage('Compte supprimé.')
      load()
    } catch (error) { setMessage(error.message) }
  }

  if (loading) return <section className="admin-page"><p>Chargement de l’administration…</p></section>
  const cards = dashboard ? [
    ['Utilisateurs', dashboard.users, `${dashboard.active_users} actifs`, '♙'],
    ['Médicaments', dashboard.medications, 'Dans le catalogue', '✚'],
    ['Ordonnances', dashboard.prescriptions, 'Importées', '▤'],
    ['Analyses', dashboard.analyses, 'Enregistrées', '◫'],
  ] : []

  return <section className="admin-page">
    <div className="admin-heading"><p className="eyebrow">Espace administrateur</p><h2>Bonjour {currentUser?.full_name || ''} <span>✦</span></h2><p>Retrouvez les informations et outils de gestion de votre plateforme.</p></div>
    {message && <p className="admin-message">{message}</p>}
    <section className="admin-stats" aria-label="Vue d’ensemble">{cards.map(([label, value, detail, icon]) => <article key={label}><div className="admin-stat-heading"><span>{label}</span><span className="admin-stat-icon" aria-hidden="true">{icon}</span></div><strong>{value}</strong><small>{detail}</small></article>)}</section>

    <section className="admin-section">
      <div className="admin-section-heading"><div><h3>Utilisateurs</h3><p>Gérez les rôles et l’accès à la plateforme.</p></div><button className="catalogue-edit" onClick={load}>Actualiser</button></div>
      <input className="admin-search" aria-label="Rechercher un utilisateur par nom ou adresse e-mail" value={userSearch} onChange={event => { setUserSearch(event.target.value); setUserOffset(0) }} placeholder="Rechercher un nom ou un e-mail" />
      <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Nom</th><th>E-mail</th><th>Rôle</th><th>État</th><th>Actions</th></tr></thead><tbody>
        {users.map(user => <tr key={user.id}><td>{user.full_name}</td><td>{user.email}</td><td><select aria-label={`Rôle de ${user.full_name}`} value={user.role} disabled={user.id === currentUser.id} onChange={event => updateUser(user, { role: event.target.value })}><option value="user">Patient</option><option value="doctor">Médecin</option><option value="admin">Administrateur</option></select></td><td><span className={user.is_active ? 'status-active' : 'status-disabled'}>{user.is_active ? 'Actif' : 'Désactivé'}</span></td><td className="admin-actions">
          <button disabled={user.id === currentUser.id} onClick={() => updateUser(user, { is_active: !user.is_active })}>{user.is_active ? 'Désactiver' : 'Réactiver'}</button>
          <button onClick={() => resetPassword(user)}>Mot de passe</button><button disabled={user.id === currentUser.id} onClick={() => deleteUser(user)}>Supprimer</button>
        </td></tr>)}
      </tbody></table>{users.length === 0 && <p className="admin-empty admin-no-users">Aucun utilisateur trouvé.</p>}</div><div className="admin-pagination"><span>{userTotal} compte(s)</span><button disabled={userOffset === 0} onClick={() => setUserOffset(offset => Math.max(0, offset - 10))}>Précédent</button><button disabled={userOffset + 10 >= userTotal} onClick={() => setUserOffset(offset => offset + 10)}>Suivant</button></div>
    </section>

    <div className="admin-bottom-grid">
      <section className="admin-section"><h3>Journal d’activité</h3>{activity.length ? <ul className="admin-activity">{activity.map(item => <li key={item.id}><strong>{item.type}</strong><span>{item.source}{item.recognized == null ? '' : ` · ${item.recognized ? 'médicament détecté' : 'sans correspondance'}`}</span><small>{item.created_at ? new Date(item.created_at).toLocaleString('fr-FR') : '—'}</small></li>)}</ul> : <p className="admin-empty">Les nouvelles analyses et actions apparaîtront ici. Aucun texte analysé n’est conservé.</p>}</section>
      <section className="admin-section"><h3>Système et paramètres</h3>{system && <ul className="system-status">
        <li><span>Base de données</span><b className={system.database ? 'ok' : 'ko'}>{system.database ? 'Opérationnelle' : 'Indisponible'}</b></li>
        <li><span>OCR.space</span><b className={system.ocr_configured ? 'ok' : 'ko'}>{system.ocr_configured ? 'Configuré' : 'Non configuré'}</b></li>
        <li><span>IA Groq</span><b className={system.ai_configured ? 'ok' : 'ko'}>{system.ai_configured ? 'Configurée' : 'Non configurée'}</b></li>
        <li><span>Environnement</span><b>{system.environment}</b></li>
      </ul>}<p className="admin-empty">Les secrets et paramètres de déploiement restent modifiables uniquement dans le fichier d’environnement du serveur.</p></section>
    </div>
  </section>
}

export default AdminPanel
