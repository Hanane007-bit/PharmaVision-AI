import { useEffect, useState } from 'react'

const emptyProfile = {
  birth_date: '', biological_sex: '', weight_kg: '', height_cm: '',
  allergies: [], medical_history: [], family_history: [], chronic_conditions: [], current_treatments: [],
  pregnancy_or_breastfeeding: '', kidney_impairment: false, liver_impairment: false,
}

const listToText = (value) => Array.isArray(value) ? value.join(', ') : (value || '')
const textToList = (value) => (Array.isArray(value) ? value : value.split(',')).map(item => item.trim()).filter(Boolean)

export default function UserProfile({ apiBase, onAuthenticated, onLogout }) {
  const [token, setToken] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [user, setUser] = useState(null)
  const [mode, setMode] = useState('login')
  const [credentials, setCredentials] = useState({ full_name: '', email: '', password: '' })
  const [profile, setProfile] = useState(emptyProfile)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const headers = () => ({ 'Content-Type': 'application/json', Authorization: `Bearer ${token}` })
  const getError = async (response) => {
    const body = await response.json().catch(() => ({}))
    return body.detail || 'Une erreur est survenue.'
  }

  useEffect(() => {
    if (!token) return
    Promise.all([
      fetch(`${apiBase}/auth/me`, { headers: { Authorization: `Bearer ${token}` } }),
      fetch(`${apiBase}/profile`, { headers: { Authorization: `Bearer ${token}` } }),
    ]).then(async ([me, savedProfile]) => {
      if (!me.ok || !savedProfile.ok) throw new Error('Votre session a expiré.')
      setUser(await me.json())
      const data = await savedProfile.json()
      setProfile({ ...emptyProfile, ...data })
    }).catch(() => {
      localStorage.removeItem('pharmavision_token')
      setToken('')
    })
  }, [token, apiBase])

  const authenticate = async (event) => {
    event.preventDefault()
    setError(''); setMessage(''); setLoading(true)
    try {
      const payload = mode === 'register' ? credentials : { email: credentials.email, password: credentials.password }
      const response = await fetch(`${apiBase}/auth/${mode === 'register' ? 'register' : 'login'}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
      })
      if (!response.ok) throw new Error(await getError(response))
      const data = await response.json()
      localStorage.setItem('pharmavision_token', data.token)
      setUser(data.user); setToken(data.token); setMessage('Connexion réussie.'); onAuthenticated?.(data.token)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }

  const update = (field, value) => setProfile(current => ({ ...current, [field]: value }))
  const save = async (event) => {
    event.preventDefault(); setError(''); setMessage(''); setLoading(true)
    const payload = {
      ...profile,
      weight_kg: profile.weight_kg === '' ? null : Number(profile.weight_kg),
      height_cm: profile.height_cm === '' ? null : Number(profile.height_cm),
      allergies: textToList(profile.allergies), medical_history: textToList(profile.medical_history), family_history: textToList(profile.family_history),
      chronic_conditions: textToList(profile.chronic_conditions), current_treatments: textToList(profile.current_treatments),
      birth_date: profile.birth_date || null, biological_sex: profile.biological_sex || null,
      pregnancy_or_breastfeeding: profile.pregnancy_or_breastfeeding || null,
    }
    try {
      const response = await fetch(`${apiBase}/profile`, { method: 'PUT', headers: headers(), body: JSON.stringify(payload) })
      if (!response.ok) throw new Error(await getError(response))
      const saved = await response.json()
      setProfile({ ...saved, allergies: listToText(saved.allergies), medical_history: listToText(saved.medical_history), family_history: listToText(saved.family_history), chronic_conditions: listToText(saved.chronic_conditions), current_treatments: listToText(saved.current_treatments) })
      setMessage('Dossier de santé enregistré.')
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }

  if (!user) return <section className="profile-page auth-page">
    <p className="eyebrow">Espace personnel</p><h2>{mode === 'login' ? 'Connectez-vous' : 'Créer un compte'}</h2>
    <p className="profile-intro">Votre dossier est privé et servira uniquement aux futures alertes de sécurité.</p>
    <form className="profile-card profile-form" onSubmit={authenticate}>
      {mode === 'register' && <label>Nom complet<input required value={credentials.full_name} onChange={e => setCredentials(c => ({ ...c, full_name: e.target.value }))} /></label>}
      <label>Adresse e-mail<input type="email" required value={credentials.email} onChange={e => setCredentials(c => ({ ...c, email: e.target.value }))} /></label>
      <label>Mot de passe<input type="password" minLength="8" required value={credentials.password} onChange={e => setCredentials(c => ({ ...c, password: e.target.value }))} /></label>
      {error && <p className="profile-message error">{error}</p>}
      <button className="btn btn-primary" disabled={loading}>{loading ? 'Patientez…' : mode === 'login' ? 'Se connecter' : 'Créer mon compte'}</button>
    </form>
    <button className="profile-switch" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>
      {mode === 'login' ? 'Créer un compte' : 'J’ai déjà un compte'}
    </button>
  </section>

  return <section className="profile-page">
    <div className="profile-title"><div><p className="eyebrow">Espace personnel</p><h2>Dossier de santé</h2><p className="profile-intro">Bonjour {user.full_name}. Renseignez seulement les informations utiles à votre sécurité.</p></div><button className="btn-secondary profile-logout" onClick={() => { localStorage.removeItem('pharmavision_token'); setToken(''); setUser(null); setProfile(emptyProfile); onLogout?.() }}>Déconnexion</button></div>
    <div className="profile-notice">Ces informations sont déclaratives et ne constituent pas un diagnostic. Elles ne seront utilisées que pour personnaliser les futures alertes.</div>
    <form className="profile-card profile-form" onSubmit={save}>
      <div className="profile-grid">
        <label>Date de naissance<input type="date" value={profile.birth_date || ''} onChange={e => update('birth_date', e.target.value)} /></label>
        <label>Sexe biologique <select value={profile.biological_sex || ''} onChange={e => update('biological_sex', e.target.value)}><option value="">Sélectionnez</option><option value="female">Femme</option><option value="male">Homme</option></select></label>
        <label>Poids (kg)<input type="number" min="1" max="500" step="0.1" value={profile.weight_kg ?? ''} onChange={e => update('weight_kg', e.target.value)} /></label>
        <label>Taille (cm)<input type="number" min="30" max="300" step="1" value={profile.height_cm ?? ''} onChange={e => update('height_cm', e.target.value)} /></label>
      </div>
      <label>Allergies connues <textarea value={listToText(profile.allergies)} onChange={e => update('allergies', e.target.value)} placeholder="Ex. pénicilline, arachide — séparez par des virgules" /></label>
      <label>Antécédents médicaux <textarea value={listToText(profile.medical_history)} onChange={e => update('medical_history', e.target.value)} placeholder="Ex. opération, hospitalisation, antécédent familial…" /></label>
      <label>Antécédents familiaux <textarea value={listToText(profile.family_history)} onChange={e => update('family_history', e.target.value)} placeholder="Ex. mère : diabète ; père : hypertension ; sœur : cancer — séparez par des virgules" /><small>Indiquez uniquement les informations que vous souhaitez utiliser pour vos repères de prévention.</small></label>
      <label>Maladies chroniques <textarea value={listToText(profile.chronic_conditions)} onChange={e => update('chronic_conditions', e.target.value)} placeholder="Ex. diabète, hypertension, asthme…" /></label>
      <label>Traitements en cours <textarea value={listToText(profile.current_treatments)} onChange={e => update('current_treatments', e.target.value)} placeholder="Ex. metformine 500 mg, 1 comprimé matin et soir…" /></label>
      <div className="profile-grid">
        <label>Grossesse / allaitement <select value={profile.pregnancy_or_breastfeeding || ''} onChange={e => update('pregnancy_or_breastfeeding', e.target.value)}><option value="">Non renseigné</option><option value="pregnant">Enceinte</option><option value="breastfeeding">Allaitement</option><option value="no">Non concernée</option></select></label>
        <div className="checkboxes"><label><input type="checkbox" checked={profile.kidney_impairment} onChange={e => update('kidney_impairment', e.target.checked)} /> Problème rénal</label><label><input type="checkbox" checked={profile.liver_impairment} onChange={e => update('liver_impairment', e.target.checked)} /> Problème hépatique</label></div>
      </div>
      {error && <p className="profile-message error">{error}</p>}{message && <p className="profile-message success">{message}</p>}
      <button className="btn btn-primary" disabled={loading}>{loading ? 'Enregistrement…' : 'Enregistrer mon dossier'}</button>
    </form>
  </section>
}
