import { useEffect, useState } from 'react'

function PersonalizedPrevention({ apiBase, onProfile }) {
  const [topics, setTopics] = useState(null)
  const [advice, setAdvice] = useState(null)
  const [errors, setErrors] = useState({})

  useEffect(() => {
    const controller = new AbortController()
    const headers = { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }
    const load = async (path, setter, key) => {
      try {
        const response = await fetch(`${apiBase}/${path}`, { headers, signal: controller.signal })
        if (!response.ok) throw new Error('Service indisponible')
        const data = await response.json()
        if (!controller.signal.aborted) setter(data)
      } catch (err) {
        if (err.name !== 'AbortError') setErrors(current => ({ ...current, [key]: true }))
      }
    }
    load('prevention/personalized', setTopics, 'topics')
    load('prevention/advice', setAdvice, 'advice')
    return () => controller.abort()
  }, [apiBase])

  return <section className="personalized-prevention consultation-preparation">
    <p className="eyebrow">Avant votre rendez-vous</p><h2>Préparer ma consultation</h2>
    <div className="profile-notice"><strong>Des sujets à discuter, pas un programme de dépistage personnalisé.</strong> Ces repères sont généraux et dépendent des informations déclarées, parfois incomplètes. Ils ne permettent pas de conclure à l’absence de risque ; seul un professionnel peut évaluer votre situation.</div>
    <h3>Sujets liés à mon dossier</h3>
    {errors.topics ? <p className="profile-message error" role="alert">Impossible de charger les sujets liés à votre dossier.</p> : !topics ? <p>Chargement des sujets…</p> : <>
      {!topics.profile_complete && <div className="profile-card consultation-incomplete"><p>Votre dossier contient peu d’informations pour générer des sujets. Une case vide ne signifie pas qu’il n’existe aucun risque.</p><button className="btn-secondary" onClick={onProfile}>Ouvrir mon dossier</button></div>}
      {topics.points?.length > 0 ? <div className="prevention-points">{topics.points.map((point, index) => <article key={`${point.title}-${index}`}><span>À discuter</span><h3>{point.title}</h3><p>{point.action}</p><p className="consultation-basis"><strong>Pourquoi ce sujet :</strong> {point.based_on || 'Information du dossier utilisée non disponible.'}</p></article>)}</div> : topics.profile_complete && <p className="profile-intro">Aucun sujet spécifique généré par les règles disponibles. Cela n’exclut aucun risque ; discutez de vos préoccupations avec un professionnel.</p>}
    </>}
    <h3 className="consultation-section-heading">Conseils pour préparer l’échange</h3>
    {errors.advice ? <p className="profile-message error" role="alert">Impossible de charger les conseils pratiques. Les sujets ci-dessus restent consultables s’ils ont été chargés.</p> : !advice ? <p>Chargement des conseils…</p> : <div className="prevention-grid">{advice.advice.map((item, index) => <article className="prevention-card" key={`${item.title}-${index}`}><h3>{item.title}</h3><p>{item.text}</p><p className="consultation-basis"><strong>Pourquoi ce conseil :</strong> {item.based_on || 'Information utilisée non disponible pour cette version du service.'}</p><ul>{item.actions.map(action => <li key={action}>{action}</li>)}</ul>{item.source_url && <a href={item.source_url} target="_blank" rel="noreferrer">Consulter la source — Assurance Maladie</a>}</article>)}</div>}
  </section>
}

export default PersonalizedPrevention
