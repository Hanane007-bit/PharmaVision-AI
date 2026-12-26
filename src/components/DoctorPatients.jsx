import { useCallback, useEffect, useState } from 'react'

const empty = { last_name: '', first_name: '', birth_date: '', cin: '', phone: '', sex: '', email: '', city: '', address: '', coverage: '', insurance_number: '', blood_group: '', emergency_name: '', emergency_relationship: '', emergency_phone: '' }

export default function DoctorPatients({ apiBase, token, user, createOpen, setCreateOpen }) {
  const [patients, setPatients] = useState([])
  const [form, setForm] = useState(empty)
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const load = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const response = await fetch(`${apiBase}/doctor/patients`, { headers: { Authorization: `Bearer ${token}` } })
      if (!response.ok) throw new Error('Impossible de charger les patients.')
      setPatients(await response.json())
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }, [apiBase, token])
  useEffect(() => { load() }, [load])
  const submit = async event => {
    event.preventDefault(); setError(''); setSaving(true)
    try {
      const response = await fetch(`${apiBase}/doctor/patients`, { method: 'POST', headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: JSON.stringify({ ...form, blood_group: form.blood_group || null }) })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Impossible de créer le patient.')
      setPatients(current => [...current, data].sort((a, b) => a.full_name.localeCompare(b.full_name, 'fr')))
      setForm(empty); setCreateOpen(false); setSearch('')
    } catch (err) { setError(err.message) } finally { setSaving(false) }
  }
  const normalizedSearch = search.trim().toLocaleLowerCase('fr')
  const filtered = patients.filter(patient => [patient.full_name, patient.cin, patient.phone, String(patient.id)].some(value => value?.toLocaleLowerCase('fr').includes(normalizedSearch)))
  return <>
    <div className="doctor-heading"><div><p className="doctor-kicker">SUIVI DES PATIENTS</p><h1>Dossiers patients</h1><p>Consultez les dossiers que vous avez créés.</p></div><button onClick={() => { setCreateOpen(true); setError('') }}>＋ &nbsp; Nouveau patient</button></div>
    {createOpen && <div className="doctor-modal-overlay"><section className="doctor-card doctor-new-patient" role="dialog" aria-modal="true" aria-labelledby="new-patient-title"><h2 id="new-patient-title">Nouveau patient</h2><p>Ce dossier est indépendant d’un compte patient existant. Les champs marqués * sont obligatoires.</p><form onSubmit={submit} className="doctor-patient-form">
      {[["last_name", "Nom *", "text", 59], ["first_name", "Prénom *", "text", 60], ["cin", "CIN *", "text", 40], ["birth_date", "Date de naissance *", "date", 10]].map(([key, label, type, max]) => <label key={key}>{label}<input autoFocus={key === 'last_name'} type={type} maxLength={max} required value={form[key]} onChange={event => setForm({ ...form, [key]: event.target.value })} /></label>)}
      <label>Sexe *<select required value={form.sex} onChange={event => setForm({ ...form, sex: event.target.value })}><option value="">Sélectionner</option><option value="male">Masculin</option><option value="female">Féminin</option><option value="other">Autre</option></select></label>
      {[["phone", "Téléphone *", "tel", 40], ["email", "E-mail", "email", 254], ["city", "Ville", "text", 120], ["address", "Adresse", "text", 255]].map(([key, label, type, max]) => <label key={key} className={key === 'address' ? 'doctor-form-wide' : ''}>{label}<input type={type} maxLength={max} required={key === 'phone'} value={form[key]} onChange={event => setForm({ ...form, [key]: event.target.value })} /></label>)}
      <label>Couverture médicale<select value={form.coverage} onChange={event => setForm({ ...form, coverage: event.target.value })}><option value="">Non renseignée</option><option>AMO / CNSS</option><option>AMO / CNOPS</option><option>Assurance privée</option><option>Autre</option><option>Aucune</option></select></label>
      <label>N° d’immatriculation / police<input maxLength="100" value={form.insurance_number} onChange={event => setForm({ ...form, insurance_number: event.target.value })} /></label>
      <label>Médecin du dossier<input value={user.full_name} readOnly /></label><label>Groupe sanguin<select value={form.blood_group} onChange={event => setForm({ ...form, blood_group: event.target.value })}><option value="">Inconnu</option>{['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map(group => <option key={group}>{group}</option>)}</select></label>
      <h3 className="doctor-form-wide doctor-emergency-title">Personne à prévenir en cas d’urgence</h3>
      {[["emergency_name", "Nom complet", "text", 120], ["emergency_relationship", "Lien avec le patient", "text", 80], ["emergency_phone", "Téléphone", "tel", 40]].map(([key, label, type, max]) => <label key={key}>{label}<input type={type} maxLength={max} value={form[key]} onChange={event => setForm({ ...form, [key]: event.target.value })} /></label>)}
      {error && <p className="profile-message error doctor-form-wide" role="alert">{error}</p>}<div className="doctor-form-actions"><button type="button" onClick={() => setCreateOpen(false)}>Annuler</button><button type="submit" disabled={saving}>{saving ? 'Enregistrement…' : 'Créer le dossier'}</button></div></form></section></div>}
    {error && !createOpen && <p className="profile-message error" role="alert">{error}</p>}
    <div className="doctor-patients-toolbar"><label className="doctor-patient-search"><span aria-hidden="true">⌕</span><input type="search" aria-label="Rechercher un patient" placeholder="Rechercher par nom, CIN, téléphone ou numéro…" value={search} onChange={event => setSearch(event.target.value)} /></label></div>
    <section className="doctor-card"><div className="doctor-table-wrap"><table className="doctor-patients-table"><thead><tr><th>N° dossier</th><th>Patient</th><th>Date de naissance</th><th>CIN</th><th>Téléphone</th></tr></thead><tbody>{filtered.map(patient => <tr key={patient.id}><td>#{patient.id}</td><td>{patient.full_name}</td><td>{patient.birth_date ? new Date(`${patient.birth_date}T00:00:00`).toLocaleDateString('fr-FR') : '—'}</td><td>{patient.cin || '—'}</td><td>{patient.phone || '—'}</td></tr>)}</tbody></table></div>{loading ? <p className="doctor-empty">Chargement des dossiers…</p> : !filtered.length && <p className="doctor-empty">{error ? 'Les dossiers ne peuvent pas être affichés.' : search ? 'Aucun patient ne correspond à cette recherche.' : 'Aucun patient enregistré pour le moment.'}</p>}</section>
  </>
}
