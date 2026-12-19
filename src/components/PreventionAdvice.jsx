import { useEffect, useState } from 'react'

export default function PreventionAdvice({ apiBase }) {
  const [token] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!token) return
    fetch(`${apiBase}/prevention/advice`, { headers: { Authorization: `Bearer ${token}` } })
      .then(async response => {
        const body = await response.json().catch(() => ({}))
        if (!response.ok) throw new Error(body.detail || 'Impossible de charger les conseils.')
        return body
      })
      .then(setData)
      .catch(err => setError(err.message))
  }, [apiBase, token])

  if (!token) return <section className="prevention-page"><p className="eyebrow">Prévention</p><h2>Connectez-vous d’abord</h2><p className="profile-intro">Les conseils de prévention utilisent votre dossier et vos traitements actifs. Ouvrez « Mon dossier » pour vous connecter.</p></section>
  return <section className="prevention-page">
    <p className="eyebrow">Prévention et suivi</p><h2>Conseils de prévention</h2><p className="profile-intro">Des rappels simples basés sur les informations que vous avez déclarées. Cet écran ne prédit aucune maladie et ne remplace pas une consultation.</p>
    {error && <p className="profile-message error">{error}</p>}
    {!data && !error && <p className="catalogue-empty">Préparation de vos conseils…</p>}
    {data && <><div className="prevention-disclaimer">{data.disclaimer}</div><div className="prevention-grid">{data.advice.map((item, index) => <article className="prevention-card" key={`${item.title}-${index}`}><h3>{item.title}</h3><p>{item.text}</p><ul>{item.actions.map(action => <li key={action}>{action}</li>)}</ul>{item.source_url && <a href={item.source_url} target="_blank" rel="noreferrer">En savoir plus — Assurance Maladie</a>}</article>)}</div></>}
  </section>
}
