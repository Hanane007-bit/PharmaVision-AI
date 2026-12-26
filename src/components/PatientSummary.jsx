import { useEffect, useState } from 'react'
import CompactPatientList from './CompactPatientList'

export default function PatientSummary({ apiBase, token, user, activePage, onOpenProfile }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const load = async () => {
      try {
        const headers = { Authorization: `Bearer ${token}` }
        const responses = await Promise.all(['profile', 'active-treatments'].map(path => fetch(`${apiBase}/${path}`, { headers, signal: controller.signal })))
        if (responses.some(response => !response.ok)) throw new Error('Chargement impossible')
        const [profile, treatments] = await Promise.all(responses.map(response => response.json()))
        if (!controller.signal.aborted) { setData({ profile, treatments }); setError(false) }
      } catch (err) {
        if (err.name !== 'AbortError') { setData(null); setError(true) }
      }
    }
    load()
    window.addEventListener('patient-data-updated', load)
    return () => { controller.abort(); window.removeEventListener('patient-data-updated', load) }
  }, [apiBase, token, activePage])

  return <aside className="patient-summary" aria-label="Informations du patient">
    <div className="patient-summary-heading"><div><p className="eyebrow">Mon dossier</p><h2>Informations du patient</h2><strong>{user?.full_name || 'Patient'}</strong></div><button type="button" onClick={onOpenProfile}>Voir mon dossier →</button></div>
    {error ? <p>Informations indisponibles. Réessayez en changeant de page.</p> : !data ? <p>Chargement…</p> : <>
      <dl>
        <div><dt>Date de naissance</dt><dd>{data.profile.birth_date ? new Date(`${data.profile.birth_date}T00:00:00`).toLocaleDateString('fr-FR') : 'Non renseignée'}</dd></div>
        <div><dt>Allergies déclarées</dt><dd><CompactPatientList values={data.profile.allergies} empty={data.profile.allergy_status === 'none_known' ? 'Aucune allergie connue' : data.profile.allergy_status === 'unknown' ? 'Je ne sais pas' : 'Non renseigné'} /></dd></div>
        <div><dt>Maladies chroniques</dt><dd><CompactPatientList values={data.profile.chronic_conditions} /></dd></div>
        <div><dt>Traitements actifs</dt><dd><CompactPatientList values={data.treatments.map(item => item.name)} empty="Aucun enregistré" /></dd></div>
      </dl>
    </>}
  </aside>
}
