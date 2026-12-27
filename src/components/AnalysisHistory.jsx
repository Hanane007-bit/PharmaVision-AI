import { useEffect, useState } from 'react'

function AnalysisHistory({ apiBase, onAnalyze }) {
  const [analyses, setAnalyses] = useState([])
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    fetch(`${apiBase}/my-analyses`, { headers: { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` } })
      .then(response => response.ok ? response.json() : [])
      .then(setAnalyses)
      .catch(() => setAnalyses([]))
      .finally(() => setLoading(false))
  }, [apiBase])
  return <section className="analysis-history-page">
    <p className="eyebrow">Suivi personnel</p><h2>Historique des recherches</h2><p className="profile-intro">Retrouvez vos recherches de médicaments. Le texte fourni n’est pas conservé.</p>
    {loading ? <p>Chargement…</p> : analyses.length ? <section className="analysis-history-list">{analyses.map(analysis => <article key={analysis.id}><div><strong>{analysis.recognized ? 'Médicament détecté' : 'Recherche sans correspondance'}</strong><p>{analysis.source === 'text' ? 'Recherche à partir d’un texte' : 'Recherche de médicament'}</p><small>{analysis.created_at ? new Date(analysis.created_at).toLocaleString('fr-FR') : 'Date indisponible'}</small></div><span className={analysis.recognized ? 'status-active' : 'role-badge user'}>{analysis.recognized ? 'Détecté' : 'À vérifier'}</span></article>)}</section> : <section className="profile-card analysis-history-empty"><h3>Aucune recherche enregistrée</h3><p>Vos prochaines recherches de médicaments réalisées en étant connecté apparaîtront ici.</p><button className="btn btn-primary" onClick={onAnalyze}>Identifier un médicament</button></section>}
  </section>
}

export default AnalysisHistory
