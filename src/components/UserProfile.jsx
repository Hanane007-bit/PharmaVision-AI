import { useEffect, useState } from 'react'

const emptyProfile = {
  birth_date: '', biological_sex: '', weight_kg: '', height_cm: '',
  allergies: [], allergy_status: 'unreported', allergy_details: [], medical_history: [], family_history: [], chronic_conditions: [], current_treatments: [],
  pregnancy_or_breastfeeding: '', kidney_impairment: false, liver_impairment: false,
}

const listToText = (value) => Array.isArray(value) ? value.join(', ') : (value || '')
const textToList = (value) => (Array.isArray(value) ? value : value.split(',')).map(item => item.trim()).filter(Boolean)
const allergyEntries = (data) => data.allergy_details?.length ? data.allergy_details : (data.allergies || []).map(substance => ({ substance, reaction: '', approximate_date: '' }))

export default function UserProfile({ apiBase, onAuthenticated }) {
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
      setProfile({ ...emptyProfile, ...data, allergy_status: data.allergy_status || (data.allergies?.length ? 'declared' : 'unreported'), allergy_details: allergyEntries(data) })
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
  const updateAllergy = (index, field, value) => setProfile(current => ({ ...current, allergy_details: current.allergy_details.map((entry, i) => i === index ? { ...entry, [field]: value } : entry) }))
  const changeAllergyStatus = status => {
    if (status !== 'declared' && profile.allergy_details.some(entry => Object.values(entry).some(value => value.trim())) && !window.confirm('Changer ce statut supprimera les allergies et leurs détails lors de l’enregistrement. Continuer ?')) return
    setProfile(current => ({ ...current, allergy_status: status, allergy_details: status === 'declared' ? (current.allergy_details.length ? current.allergy_details : [{ substance: '', reaction: '', approximate_date: '' }]) : [], allergies: status === 'declared' ? current.allergies : [] }))
  }
  const save = async (event) => {
    event.preventDefault(); setError(''); setMessage(''); setLoading(true)
    const payload = {
      ...profile,
      weight_kg: profile.weight_kg === '' ? null : Number(profile.weight_kg),
      height_cm: profile.height_cm === '' ? null : Number(profile.height_cm),
      allergies: profile.allergy_status === 'declared' ? profile.allergy_details.map(entry => entry.substance.trim()) : [],
      allergy_details: profile.allergy_status === 'declared' ? profile.allergy_details.map(entry => ({ substance: entry.substance.trim(), reaction: entry.reaction.trim(), approximate_date: entry.approximate_date.trim() })) : [],
      medical_history: textToList(profile.medical_history), family_history: textToList(profile.family_history),
      chronic_conditions: textToList(profile.chronic_conditions), current_treatments: textToList(profile.current_treatments),
      birth_date: profile.birth_date || null, biological_sex: profile.biological_sex || null,
      pregnancy_or_breastfeeding: profile.pregnancy_or_breastfeeding || null,
    }
    try {
      const response = await fetch(`${apiBase}/profile`, { method: 'PUT', headers: headers(), body: JSON.stringify(payload) })
      if (!response.ok) throw new Error(await getError(response))
      const saved = await response.json()
      window.dispatchEvent(new Event('patient-data-updated'))
      setProfile({ ...saved, allergy_details: allergyEntries(saved), medical_history: listToText(saved.medical_history), family_history: listToText(saved.family_history), chronic_conditions: listToText(saved.chronic_conditions), current_treatments: listToText(saved.current_treatments) })
      setMessage('Dossier de santé enregistré.')
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }

  if (!user) return <section className="profile-page auth-page">
    <div className="auth-brand"><span>PharmaVision-AI</span></div>
    <h2>{mode === 'login' ? 'Connexion — PharmaVision-AI' : 'Créer un compte'}</h2>
    <p className="profile-intro">Votre espace de suivi médicamenteux et de santé</p>
    <form className="profile-form auth-form" onSubmit={authenticate}>
      {mode === 'register' && <label>Nom complet<input required value={credentials.full_name} onChange={e => setCredentials(c => ({ ...c, full_name: e.target.value }))} /></label>}
      <label>Adresse e-mail<input type="email" autoComplete="email" required value={credentials.email} onChange={e => setCredentials(c => ({ ...c, email: e.target.value }))} /></label>
      <label>Mot de passe<input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} minLength="8" required value={credentials.password} onChange={e => setCredentials(c => ({ ...c, password: e.target.value }))} /></label>
      {error && <p className="profile-message error">{error}</p>}
      <button className="auth-submit" disabled={loading}>{loading ? 'Patientez…' : mode === 'login' ? 'Se connecter' : 'Créer mon compte'}</button>
    </form>
    <button className="profile-switch" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>
      {mode === 'login' ? 'Créer un compte' : 'J’ai déjà un compte'}
    </button>
  </section>

  return <section className="profile-page">
    <div className="profile-title"><div><p className="eyebrow">Espace personnel</p><h2>Dossier de santé</h2><p className="profile-intro">Bonjour {user.full_name}. Renseignez seulement les informations utiles à votre sécurité.</p></div></div>
    <div className="profile-notice">Ces informations sont déclaratives et ne constituent pas un diagnostic. Elles ne seront utilisées que pour personnaliser les futures alertes.</div>
    <form className="profile-card profile-form" onSubmit={save}>
      <div className="profile-grid">
        <label>Date de naissance<input type="date" value={profile.birth_date || ''} onChange={e => update('birth_date', e.target.value)} /></label>
        <label>Sexe biologique <select value={profile.biological_sex || ''} onChange={e => update('biological_sex', e.target.value)}><option value="">Sélectionnez</option><option value="female">Femme</option><option value="male">Homme</option></select></label>
        <label>Poids (kg)<input type="number" min="1" max="500" step="0.1" value={profile.weight_kg ?? ''} onChange={e => update('weight_kg', e.target.value)} /></label>
        <label>Taille (cm)<input type="number" min="30" max="300" step="1" value={profile.height_cm ?? ''} onChange={e => update('height_cm', e.target.value)} /></label>
      </div>
      <fieldset className="allergy-fieldset"><legend>Allergies et réactions suspectées</legend><p>Ces informations sont déclaratives. Une substance suspectée n’est pas nécessairement une allergie confirmée.</p><label>Situation concernant les allergies<select value={profile.allergy_status} onChange={e => changeAllergyStatus(e.target.value)}><option value="unreported">Non renseigné</option><option value="unknown">Je ne sais pas</option><option value="none_known">Aucune allergie connue</option><option value="declared">J’ai une ou plusieurs allergies ou réactions suspectées</option></select></label>
        {profile.allergy_status === 'declared' && <div className="allergy-list">{profile.allergy_details.map((entry, index) => <section className="allergy-entry" key={index}><div className="allergy-entry-heading"><strong>Allergie ou réaction {index + 1}</strong>{profile.allergy_details.length > 1 && <button type="button" onClick={() => setProfile(current => ({ ...current, allergy_details: current.allergy_details.filter((_, i) => i !== index) }))}>Retirer</button>}</div><label>Substance suspectée<input required maxLength="255" value={entry.substance} onChange={e => updateAllergy(index, 'substance', e.target.value)} placeholder="Ex. pénicilline" /></label><label>Réaction observée (facultatif)<input maxLength="500" value={entry.reaction} onChange={e => updateAllergy(index, 'reaction', e.target.value)} placeholder="Ex. éruption cutanée" /></label><label>Date approximative (facultatif)<input maxLength="100" value={entry.approximate_date} onChange={e => updateAllergy(index, 'approximate_date', e.target.value)} placeholder="Ex. 2020 ou enfance" /></label></section>)}<button className="btn-secondary allergy-add" type="button" disabled={profile.allergy_details.length >= 50} onClick={() => setProfile(current => ({ ...current, allergy_details: [...current.allergy_details, { substance: '', reaction: '', approximate_date: '' }] }))}>Ajouter une substance</button></div>}
      </fieldset>
      <label>Antécédents médicaux <textarea value={listToText(profile.medical_history)} onChange={e => update('medical_history', e.target.value)} placeholder="Ex. opération, hospitalisation, antécédent familial…" /></label>
      <label>Antécédents familiaux <textarea value={listToText(profile.family_history)} onChange={e => update('family_history', e.target.value)} placeholder="Ex. mère : diabète ; père : hypertension ; sœur : cancer — séparez par des virgules" /><small>Indiquez uniquement les informations que vous souhaitez utiliser pour vos repères de prévention.</small></label>
      <label>Maladies chroniques <textarea value={listToText(profile.chronic_conditions)} onChange={e => update('chronic_conditions', e.target.value)} placeholder="Ex. diabète, hypertension, asthme…" /></label>
      <div className="profile-grid">
        <label>Grossesse / allaitement <select value={profile.pregnancy_or_breastfeeding || ''} onChange={e => update('pregnancy_or_breastfeeding', e.target.value)}><option value="">Non renseigné</option><option value="pregnant">Enceinte</option><option value="breastfeeding">Allaitement</option><option value="no">Non concernée</option></select></label>
        <div className="checkboxes"><label><input type="checkbox" checked={profile.kidney_impairment} onChange={e => update('kidney_impairment', e.target.checked)} /> Problème rénal</label><label><input type="checkbox" checked={profile.liver_impairment} onChange={e => update('liver_impairment', e.target.checked)} /> Problème hépatique</label></div>
      </div>
      {error && <p className="profile-message error">{error}</p>}{message && <p className="profile-message success">{message}</p>}
      <button className="btn btn-primary" disabled={loading}>{loading ? 'Enregistrement…' : 'Enregistrer mon dossier'}</button>
    </form>
  </section>
}
