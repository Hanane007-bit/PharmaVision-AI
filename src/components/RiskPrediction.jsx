import { useState } from 'react'

const initialFeatures = {
  age: '', medication_count: '', allergies_count: 0, chronic_conditions_count: 0,
  kidney_impairment: false, liver_impairment: false, high_risk_interaction_count: 0,
}

const levelLabels = { routine: 'Suivi habituel', review: 'Vérification recommandée', priority: 'Vérification prioritaire' }

export default function RiskPrediction({ apiBase }) {
  const [features, setFeatures] = useState(initialFeatures)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const update = (field, value) => setFeatures(current => ({ ...current, [field]: value }))
  const predict = async (event) => {
    event.preventDefault()
    setError(''); setResult(null); setLoading(true)
    const payload = Object.fromEntries(Object.entries(features).map(([key, value]) => [key, typeof value === 'boolean' ? value : Number(value)]))
    try {
      const response = await fetch(`${apiBase}/predict-risk`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }, body: JSON.stringify(payload),
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.detail || 'La prédiction est indisponible. Entraînez d’abord le modèle ML.')
      setResult(data)
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }

  return <section className="risk-page">
    <p className="eyebrow">Supervision MLOps · administration</p>
    <h2>Priorisation des alertes à vérifier</h2>
    <p className="profile-intro">Cette démonstration classe des facteurs de vigilance pour aider à prioriser une revue professionnelle. Utilisez uniquement des données fictives ou anonymisées.</p>
    <form className="profile-card risk-form" onSubmit={predict}>
      <div className="profile-grid">
        <label>Âge <input type="number" min="0" max="120" required value={features.age} onChange={event => update('age', event.target.value)} /></label>
        <label>Nombre de médicaments <input type="number" min="0" max="50" required value={features.medication_count} onChange={event => update('medication_count', event.target.value)} /></label>
        <label>Nombre d’allergies <input type="number" min="0" max="50" value={features.allergies_count} onChange={event => update('allergies_count', event.target.value)} /></label>
        <label>Maladies chroniques <input type="number" min="0" max="50" value={features.chronic_conditions_count} onChange={event => update('chronic_conditions_count', event.target.value)} /></label>
        <label>Interactions à risque connues <input type="number" min="0" max="20" value={features.high_risk_interaction_count} onChange={event => update('high_risk_interaction_count', event.target.value)} /></label>
        <div className="checkboxes risk-checkboxes">
          <label><input type="checkbox" checked={features.kidney_impairment} onChange={event => update('kidney_impairment', event.target.checked)} /> Atteinte rénale</label>
          <label><input type="checkbox" checked={features.liver_impairment} onChange={event => update('liver_impairment', event.target.checked)} /> Atteinte hépatique</label>
        </div>
      </div>
      <button className="btn btn-primary" disabled={loading}>{loading ? 'Calcul en cours…' : 'Prioriser la vérification'}</button>
    </form>
    {error && <p className="profile-message error">{error}</p>}
    {result && <section className={`risk-result ${result.priority_level}`}><p className="eyebrow">Priorité de revue</p><h3>{levelLabels[result.priority_level] || result.priority_level}</h3><p className="risk-confidence">Confiance technique du modèle : <strong>{Math.round(result.confidence * 100)} %</strong></p><p>Version du modèle : {result.model_version}</p><h4>Facteurs déclarés</h4><ul className="risk-factors">{result.factors.map(factor => <li key={factor}>{factor}</li>)}</ul><p className="risk-disclaimer">{result.disclaimer}</p></section>}
  </section>
}
