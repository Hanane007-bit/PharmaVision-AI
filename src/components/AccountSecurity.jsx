import { useState } from 'react'

function AccountSecurity({ apiBase, onLogout, user }) {
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' })
  const [message, setMessage] = useState('')
  const request = async event => { event.preventDefault(); try { const response = await fetch(`${apiBase}/account/change-password`, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }, body: JSON.stringify(passwords) }); if (!response.ok) { const data = await response.json(); throw new Error(data.detail || 'Modification impossible.') } setPasswords({ current_password: '', new_password: '' }); window.alert('Mot de passe modifié. Reconnectez-vous avec votre nouveau mot de passe.'); onLogout(true) } catch (error) { setMessage(error.message) } }
  const deleteAccount = async () => { if (!window.confirm('Supprimer définitivement votre compte et toutes vos données ? Cette action est irréversible.')) return; const response = await fetch(`${apiBase}/account`, { method: 'DELETE', headers: { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` } }); if (response.ok) onLogout(true); else setMessage('Suppression impossible.') }
  const exportPdf = async () => {
    const popup = window.open('', '_blank')
    if (!popup) return setMessage('Autorisez les fenêtres contextuelles pour exporter vos données.')
    try {
      const headers = { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }
      const responses = await Promise.all(['profile', 'active-treatments', 'prescriptions'].map(path => fetch(`${apiBase}/${path}`, { headers })))
      if (responses.some(response => !response.ok)) throw new Error('Les données ne sont pas toutes disponibles.')
      const [profile, treatments, prescriptions] = await Promise.all(responses.map(response => response.json()))
      const doc = popup.document
      doc.title = 'Mes données PharmaVision-AI'
      const append = (parent, tag, value) => { const node = doc.createElement(tag); node.textContent = value; parent.appendChild(node); return node }
      append(doc.body, 'h1', 'Mes données PharmaVision-AI')
      append(doc.body, 'p', `Exporté le ${new Date().toLocaleString('fr-FR')}`)
      append(doc.body, 'h2', 'Dossier de santé'); append(doc.body, 'pre', JSON.stringify(profile, null, 2))
      append(doc.body, 'h2', 'Traitements'); const list = append(doc.body, 'ul', '')
      if (!treatments.length) append(list, 'li', 'Aucun traitement actif enregistré')
      treatments.forEach(item => append(list, 'li', `${item.name} — ${item.dosage || 'dosage non renseigné'}`))
      append(doc.body, 'h2', 'Ordonnances'); append(doc.body, 'p', `${prescriptions.length} ordonnance(s) enregistrée(s)`)
      popup.focus(); popup.print()
    } catch { popup.close(); setMessage('Export impossible : les données ne sont pas toutes disponibles.') }
  }
  return <section className="account-security-page"><p className="eyebrow">Compte</p><h2>Mon profil</h2><section className="profile-card account-identity"><h3>Informations du compte</h3><p><strong>Nom :</strong> {user?.full_name}</p><p><strong>Adresse e-mail :</strong> {user?.email}</p></section><h3>Sécurité et données</h3><p>La déconnexion et le changement de mot de passe déconnectent aussi les autres appareils lorsque le serveur est accessible.</p>{message && <p className="profile-message success">{message}</p>}<section className="profile-card"><h3>Modifier mon mot de passe</h3><form className="profile-form" onSubmit={request}><label>Mot de passe actuel<input required type="password" value={passwords.current_password} onChange={event => setPasswords(current => ({ ...current, current_password: event.target.value }))} /></label><label>Nouveau mot de passe<input required minLength="8" type="password" value={passwords.new_password} onChange={event => setPasswords(current => ({ ...current, new_password: event.target.value }))} /></label><button className="btn btn-primary">Enregistrer le mot de passe</button></form></section><section className="profile-card account-action-card"><h3>Exporter mes données</h3><p>Ouvre une version imprimable de votre dossier ; sélectionnez « Enregistrer au format PDF » dans la boîte d’impression.</p><button className="catalogue-edit" onClick={exportPdf}>Exporter en PDF</button></section><section className="profile-card account-danger"><h3>Supprimer mon compte</h3><p>Cette action supprime définitivement votre dossier, vos traitements, ordonnances et rappels.</p><button className="catalogue-delete" onClick={deleteAccount}>Supprimer mon compte</button></section></section>
}

export default AccountSecurity
