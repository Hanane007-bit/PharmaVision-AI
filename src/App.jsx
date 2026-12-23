import { useEffect, useState } from 'react'
import TextInput from './components/TextInput'
import CameraCapture from './components/CameraCapture'
import ProcessingDashboard from './components/ProcessingDashboard'
import ResultCards from './components/ResultCards'
import EntityHighlighter from './components/EntityHighlighter'
import InsightsPanel from './components/InsightsPanel'
import MedicationCatalog from './components/MedicationCatalog'
import UserProfile from './components/UserProfile'
import PrescriptionImport from './components/PrescriptionImport'
import ActiveTreatments from './components/ActiveTreatments'
import RiskPrediction from './components/RiskPrediction'
import AdminPanel from './components/AdminPanel'
import MedicationCreate from './components/MedicationCreate'
import UserDashboard from './components/UserDashboard'
import AnalysisHistory from './components/AnalysisHistory'
import Reminders from './components/Reminders'
import AccountSecurity from './components/AccountSecurity'
import HealthSafety from './components/HealthSafety'
import './App.css'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

function App() {
  const [inputText, setInputText] = useState('')
  const [inputMode, setInputMode] = useState('text') // 'text' or 'camera'
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [results, setResults] = useState(null)
  const [visionResults, setVisionResults] = useState(null) // Vision recognition results
  const [error, setError] = useState(null)
  const [processingSteps, setProcessingSteps] = useState([])
  const [ocrResult, setOcrResult] = useState(null)
  const [activePage, setActivePage] = useState('dashboard')
  const [authToken, setAuthToken] = useState(() => localStorage.getItem('pharmavision_token') || '')
  const [authChecked, setAuthChecked] = useState(false)
  const [currentUser, setCurrentUser] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(true)

  useEffect(() => {
    if (!authToken) { setAuthChecked(true); return }
    fetch(`${API_BASE}/auth/me`, { headers: { Authorization: `Bearer ${authToken}` } })
      .then(response => {
        if (!response.ok) throw new Error('Session expirée')
        return response.json()
      })
      .then(user => { setCurrentUser(user); setActivePage(user.role === 'admin' ? 'admin' : 'dashboard'); setAuthChecked(true) })
      .catch(() => {
        localStorage.removeItem('pharmavision_token')
        setAuthToken('')
        setCurrentUser(null)
        setAuthChecked(true)
      })
  }, [authToken])

  const handleAuthenticated = (token) => {
    setAuthToken(token)
    setActivePage('dashboard')
  }

  const handleLogout = () => {
    localStorage.removeItem('pharmavision_token')
    setAuthToken('')
    setCurrentUser(null)
    setActivePage('dashboard')
  }

  if (!authChecked) return <div className="app auth-loading"><img className="logo-icon" src="/pharmavision-logo.svg" alt="" /><p>Vérification de votre session…</p></div>

  if (!authToken) return <div className="app auth-gate">
    <header className="header"><div className="header-content"><div className="logo"><img className="logo-icon" src="/pharmavision-logo.svg" alt="Logo PharmaVision-AI" /><h1>PharmaVision-AI</h1></div><p className="subtitle">Votre espace personnel de suivi médicamenteux</p></div></header>
    <main className="main"><div className="container"><UserProfile apiBase={API_BASE} onAuthenticated={handleAuthenticated} /></div></main>
  </div>

  const handleAnalyze = async (text) => {
    setInputText(text)
    setIsAnalyzing(true)
    setError(null)
    setResults(null)
    setOcrResult(null)

    // Initialize processing steps
    const steps = [
      { name: 'Prétraitement du texte', status: 'pending' },
      { name: 'Extraction des entités', status: 'pending' },
      { name: 'Classification des sections', status: 'pending' },
      { name: 'Analyse du dosage', status: 'pending' },
      { name: 'Détection des avertissements', status: 'pending' },
      { name: 'Analyse IA', status: 'pending' },
      { name: 'Génération du résultat', status: 'pending' },
    ]
    setProcessingSteps(steps)

    // Simulate step progression
    for (let i = 0; i < steps.length - 1; i++) {
      await new Promise(resolve => setTimeout(resolve, 300))
      setProcessingSteps(prev => {
        const updated = [...prev]
        updated[i].status = 'completed'
        if (i + 1 < updated.length) {
          updated[i + 1].status = 'running'
        }
        return updated
      })
    }

    try {
      const response = await fetch(`${API_BASE}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${authToken}` },
        body: JSON.stringify({ text, use_llm: true }),
      })

      if (!response.ok) throw new Error(`Échec de l’analyse : ${response.statusText}`)

      const data = await response.json()
      setResults(data)
      setProcessingSteps(prev => prev.map(s => ({ ...s, status: 'completed' })))
    } catch (err) {
      setError(err.message)
      setProcessingSteps(prev => {
        const updated = [...prev]
        const running = updated.findIndex(s => s.status === 'running')
        if (running !== -1) updated[running].status = 'error'
        return updated
      })
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleImageCapture = async (base64Image) => {
    setIsAnalyzing(true)
    setError(null)
    setResults(null)
    setOcrResult(null)

    // Initialize OCR processing steps
    const steps = [
      { name: 'Traitement de l’image', status: 'running' },
      { name: 'Extraction OCR', status: 'pending' },
      { name: 'Prétraitement du texte', status: 'pending' },
      { name: 'Extraction des entités', status: 'pending' },
      { name: 'Classification des sections', status: 'pending' },
      { name: 'Analyse du dosage', status: 'pending' },
      { name: 'Détection des avertissements', status: 'pending' },
      { name: 'Génération du résultat', status: 'pending' },
    ]
    setProcessingSteps(steps)

    try {
      const response = await fetch(`${API_BASE}/ocr`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image: base64Image, use_llm: true }),
      })

      // Mark OCR steps as complete
      setProcessingSteps(prev => prev.map((s, i) =>
        i < 2 ? { ...s, status: 'completed' } : s
      ))

      if (!response.ok) {
        const errData = await response.json()
        throw new Error(errData.detail || 'Échec de l’analyse OCR')
      }

      const data = await response.json()

      if (data.ocr_result) {
        setOcrResult(data.ocr_result)
        setInputText(data.ocr_result.text || '')
      }

      if (data.analysis) {
        setResults(data.analysis)
        setProcessingSteps(prev => prev.map(s => ({ ...s, status: 'completed' })))
      } else {
        setError(data.message || 'Aucun texte n’a pu être extrait de l’image')
        setProcessingSteps(prev => prev.map((s, i) =>
          i < 2 ? s : { ...s, status: 'error' }
        ))
      }
    } catch (err) {
      setError(err.message)
      setProcessingSteps(prev => {
        const running = prev.findIndex(s => s.status === 'running')
        return prev.map((s, i) => i === running ? { ...s, status: 'error' } : s)
      })
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleVisionRecognize = async (base64Image) => {
    setIsAnalyzing(true)
    setError(null)
    setResults(null)
    setVisionResults(null)
    setOcrResult(null)

    // Initialize Vision processing steps
    const steps = [
      { name: 'Traitement de l’image', status: 'running' },
      { name: 'Analyse Vision IA', status: 'pending' },
      { name: 'Reconnaissance du produit', status: 'pending' },
      { name: 'Extraction des informations', status: 'pending' },
    ]
    setProcessingSteps(steps)

    try {
      // Mark first step complete
      await new Promise(resolve => setTimeout(resolve, 300))
      setProcessingSteps(prev => {
        const updated = [...prev]
        updated[0].status = 'completed'
        updated[1].status = 'running'
        return updated
      })

      const response = await fetch(`${API_BASE}/recognize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image: base64Image }),
      })

      if (!response.ok) {
        const errData = await response.json()
        throw new Error(errData.detail || 'Échec de la reconnaissance visuelle')
      }

      const data = await response.json()
      setVisionResults(data)
      setProcessingSteps(prev => prev.map(s => ({ ...s, status: 'completed' })))
    } catch (err) {
      setError(err.message)
      setProcessingSteps(prev => {
        const running = prev.findIndex(s => s.status === 'running')
        return prev.map((s, i) => i === running ? { ...s, status: 'error' } : s)
      })
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleReset = () => {
    setInputText('')
    setResults(null)
    setVisionResults(null)
    setError(null)
    setProcessingSteps([])
    setOcrResult(null)
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div className="logo">
            <img className="logo-icon" src="/pharmavision-logo.svg" alt="Logo PharmaVision-AI" />
            <h1>PharmaVision-AI</h1>
          </div>
          <p className="subtitle">Analyse intelligente des emballages de médicaments</p>
          <button className={`sidebar-toggle ${sidebarOpen ? 'open' : ''}`} onClick={() => setSidebarOpen(open => !open)} aria-expanded={sidebarOpen} aria-label={sidebarOpen ? 'Masquer le menu' : 'Afficher le menu'} title={sidebarOpen ? 'Masquer le menu' : 'Afficher le menu'}>
            <span></span><span></span><span></span>
          </button>
        </div>
      </header>

      <main className="main">
        <div className={`app-workspace ${sidebarOpen ? '' : 'sidebar-collapsed'}`}>
          <aside className="app-sidebar">
            {currentUser?.role === 'admin'
              ? <div className="user-identity admin-identity"><span>Administrateur connecté</span><strong>{currentUser?.full_name || 'Administrateur'}</strong><small>Accès sécurisé</small></div>
              : <button className="user-identity" onClick={() => setActivePage('profile')}><span>Utilisateur connecté</span><strong>{currentUser?.full_name || 'Utilisateur'}</strong><small>Voir mon dossier →</small></button>}
            <div className="sidebar-divider" />
            <span className="services-label">{currentUser?.role === 'admin' ? 'Administration' : 'Services'}</span>
            <nav className="app-nav" aria-label="Navigation principale">
              {currentUser?.role === 'admin' ? <>
              <button className={activePage === 'admin' ? 'active' : ''} onClick={() => setActivePage('admin')}>Tableau de bord</button>
              <button className={activePage === 'catalogue' ? 'active' : ''} onClick={() => setActivePage('catalogue')}>Catalogue</button>
              <button className={activePage === 'add-medication' ? 'active' : ''} onClick={() => setActivePage('add-medication')}>Ajouter un médicament</button>
              <button className={activePage === 'risk' ? 'active' : ''} onClick={() => setActivePage('risk')}>Priorisation ML</button>
              <button className="nav-logout" onClick={handleLogout}>Déconnexion</button>
              </> : <>
              <button className={activePage === 'dashboard' ? 'active' : ''} onClick={() => setActivePage('dashboard')}>Tableau de bord</button>
              <button className={activePage === 'analyze' ? 'active' : ''} onClick={() => setActivePage('analyze')}>Analyse</button>
              <button className={activePage === 'analysis-history' ? 'active' : ''} onClick={() => setActivePage('analysis-history')}>Mes analyses</button>
              <button className={activePage === 'reminders' ? 'active' : ''} onClick={() => setActivePage('reminders')}>Rappels</button>
              <button className={activePage === 'profile' ? 'active' : ''} onClick={() => setActivePage('profile')}>Mon dossier</button>
              <button className={activePage === 'prescriptions' ? 'active' : ''} onClick={() => setActivePage('prescriptions')}>Ordonnances</button>
              <button className={activePage === 'treatments' ? 'active' : ''} onClick={() => setActivePage('treatments')}>Traitements</button>
              <button className={activePage === 'health-safety' ? 'active' : ''} onClick={() => setActivePage('health-safety')}>Santé et sécurité</button>
              <button className={activePage === 'security' ? 'active' : ''} onClick={() => setActivePage('security')}>Sécurité et données</button>
              </>}
            </nav>
          </aside>
          <div className="container workspace-content">
          {activePage === 'admin' && currentUser?.role === 'admin' ? <AdminPanel apiBase={API_BASE} currentUser={currentUser} /> : activePage === 'add-medication' && currentUser?.role === 'admin' ? <MedicationCreate apiBase={API_BASE} onCreated={() => setActivePage('catalogue')} /> : activePage === 'risk' && currentUser?.role === 'admin' ? <RiskPrediction apiBase={API_BASE} /> : activePage === 'dashboard' && currentUser?.role !== 'admin' ? <UserDashboard apiBase={API_BASE} user={currentUser} onNavigate={setActivePage} /> : activePage === 'analysis-history' ? <AnalysisHistory apiBase={API_BASE} onAnalyze={() => setActivePage('analyze')} /> : activePage === 'reminders' ? <Reminders apiBase={API_BASE} /> : activePage === 'security' ? <AccountSecurity apiBase={API_BASE} onLogout={handleLogout} /> : activePage === 'health-safety' ? <HealthSafety apiBase={API_BASE} onNavigate={setActivePage} /> : activePage === 'catalogue' && currentUser?.role === 'admin' ? <MedicationCatalog apiBase={API_BASE} isAdmin /> : activePage === 'profile' ? <UserProfile apiBase={API_BASE} onLogout={handleLogout} /> : activePage === 'prescriptions' ? <PrescriptionImport apiBase={API_BASE} /> : activePage === 'treatments' ? <ActiveTreatments apiBase={API_BASE} /> : <>
          {!results && !visionResults ? (
            <>
              {/* Input Mode Tabs */}
              <div className="input-mode-tabs">
                <button
                  className={`tab-btn ${inputMode === 'text' ? 'active' : ''}`}
                  onClick={() => setInputMode('text')}
                >
                  📝 Saisir un texte
                </button>
                <button
                  className={`tab-btn ${inputMode === 'camera' ? 'active' : ''}`}
                  onClick={() => setInputMode('camera')}
                >
                  📷 Utiliser la caméra
                </button>
              </div>

              {inputMode === 'text' ? (
                <TextInput
                  onAnalyze={handleAnalyze}
                  isLoading={isAnalyzing}
                  apiBase={API_BASE}
                />
              ) : (
                <CameraCapture
                  onImageCapture={handleImageCapture}
                  onVisionRecognize={handleVisionRecognize}
                  isLoading={isAnalyzing}
                  apiBase={API_BASE}
                />
              )}

              {processingSteps.length > 0 && (
                <ProcessingDashboard
                  steps={processingSteps}
                  isComplete={!isAnalyzing && results !== null}
                />
              )}

              {error && (
                <div className="error-message">
                  <span className="error-icon">⚠️</span>
                  <p>{error}</p>
                  <p className="error-hint">
                    {inputMode === 'camera'
                      ? 'Vérifiez les clés API cloud et essayez une image plus nette.'
                      : 'Vérifiez que le serveur backend est démarré.'}
                  </p>
                </div>
              )}
            </>
          ) : visionResults ? (
            <div className="results-container">
              <button className="btn-reset" onClick={handleReset}>
                ← Nouvelle analyse
              </button>

              <div className="vision-result-banner">
                <span>🧠</span>
                <div>
                  <strong>Analyse OCR + IA</strong>
                  <p>
                    {visionResults.recognized
                      ? `✅ Médicament détecté`
                      : '⚠️ Non reconnu comme médicament'}
                    {' • '}
                    Confiance: {Math.round((visionResults.confidence?.overall || 0.8) * 100)}%
                    {visionResults.source && ` • Source: ${visionResults.source}`}
                  </p>
                </div>
              </div>

              <div className="vision-results-grid">
                {/* Closest Match Card - NEW & PROMINENT */}
                {visionResults.closest_medical_match && (
                  <div className="vision-card match-card">
                    <div className="vision-card-header">
                      <span>🎯</span>
                      <h3>Correspondance Médicale</h3>
                      {visionResults.closest_medical_match.category && (
                        <span className="category-badge">{visionResults.closest_medical_match.category}</span>
                      )}
                    </div>
                    <div className="vision-card-body">
                      <div className="vision-item main">
                        <span className="vision-label">Produit Standard</span>
                        <span className="vision-value large">{visionResults.closest_medical_match.name}</span>
                      </div>
                      {visionResults.closest_medical_match.description && (
                        <div className="match-description">
                          <p>{visionResults.closest_medical_match.description}</p>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Product Info Card */}
                <div className="vision-card product-card">
                  <div className="vision-card-header">
                    <span>💊</span>
                    <h3>Détails du Produit</h3>
                  </div>
                  <div className="vision-card-body">
                    {visionResults.product?.name && (
                      <div className="vision-item">
                        <span className="vision-label">Nom</span>
                        <span className="vision-value highlight">{visionResults.product.name}</span>
                      </div>
                    )}
                    {visionResults.product?.dosage && (
                      <div className="vision-item">
                        <span className="vision-label">Dosage</span>
                        <span className="vision-value">{visionResults.product.dosage}</span>
                      </div>
                    )}
                    {visionResults.product?.active_ingredient && (
                      <div className="vision-item">
                        <span className="vision-label">Substance Active</span>
                        <span className="vision-value">{visionResults.product.active_ingredient}</span>
                      </div>
                    )}
                    {visionResults.product?.form && (
                      <div className="vision-item">
                        <span className="vision-label">Forme</span>
                        <span className="vision-value">{visionResults.product.form}</span>
                      </div>
                    )}
                    {visionResults.product?.quantity && (
                      <div className="vision-item">
                        <span className="vision-label">Quantité</span>
                        <span className="vision-value">{visionResults.product.quantity}</span>
                      </div>
                    )}
                  </div>
                </div>

                {/* Instructions Card */}
                {(() => {
                  const instructions = visionResults.instructions || visionResults.detailed_info?.instructions || visionResults.analysis?.instructions
                  if (!instructions) return null
                  return (
                    <div className="vision-card">
                      <div className="vision-card-header">
                        <span>💊</span>
                        <h3>Instructions d'Utilisation</h3>
                      </div>
                      <div className="vision-card-body">
                        {instructions.dosage && (
                          <div className="vision-item">
                            <span className="vision-label">Dosage</span>
                            <span className="vision-value">{instructions.dosage}</span>
                          </div>
                        )}
                        {instructions.frequency && (
                          <div className="vision-item">
                            <span className="vision-label">Fréquence</span>
                            <span className="vision-value">{instructions.frequency}</span>
                          </div>
                        )}
                        {instructions.max_daily && (
                          <div className="vision-item">
                            <span className="vision-label">Maximum Journalier</span>
                            <span className="vision-value">{instructions.max_daily}</span>
                          </div>
                        )}
                        {instructions.duration && (
                          <div className="vision-item">
                            <span className="vision-label">Durée</span>
                            <span className="vision-value">{instructions.duration}</span>
                          </div>
                        )}
                        {instructions.administration && (
                          <div className="vision-item">
                            <span className="vision-label">Voie d'Administration</span>
                            <span className="vision-value">{instructions.administration}</span>
                          </div>
                        )}
                        {instructions.special_instructions && instructions.special_instructions.length > 0 && (
                          <div className="info-section">
                            <span className="vision-label">Instructions Spéciales</span>
                            <ul className="vision-list">
                              {instructions.special_instructions.map((inst, i) => (
                                <li key={i}>{inst}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </div>
                  )
                })()}

                {/* Warnings Card */}
                {(() => {
                  const warnings = visionResults.warnings || visionResults.detailed_info?.warnings || visionResults.analysis?.warnings || []
                  return warnings.length > 0 && (
                  <div className="vision-card warning-card">
                    <div className="vision-card-header">
                      <span>⚠️</span>
                      <h3>Avertissements</h3>
                    </div>
                    <div className="vision-card-body">
                      <ul className="vision-list warning-list">
                        {warnings.map((warn, i) => {
                          const severity = warn.severity || warn.type || 'medium'
                          const severityClass = severity.toLowerCase()
                          return (
                            <li key={i} className={`warning-item ${severityClass}`}>
                              <span className={`severity-badge ${severityClass}`}>
                                {severity === 'critical' ? '🔴' : severity === 'high' ? '🟠' : severity === 'medium' ? '🟡' : '🔵'}
                                {severity.toUpperCase()}
                              </span>
                              <span className="warning-text">{warn.text || warn}</span>
                            </li>
                          )
                        })}
                      </ul>
                    </div>
                  </div>
                  )
                })()}

                {/* Storage Card */}
                {(() => {
                  const storage = visionResults.storage || visionResults.detailed_info?.storage || visionResults.analysis?.storage
                  return storage && (
                  <div className="vision-card">
                    <div className="vision-card-header">
                      <span>📦</span>
                      <h3>Conservation</h3>
                    </div>
                    <div className="vision-card-body">
                      {storage.conditions && (
                        <div className="vision-item">
                          <span className="vision-label">Conditions</span>
                          <span className="vision-value">{storage.conditions}</span>
                        </div>
                      )}
                      {storage.expiration && (
                        <div className="vision-item">
                          <span className="vision-label">Expiration</span>
                          <span className="vision-value">{storage.expiration}</span>
                        </div>
                      )}
                    </div>
                  </div>
                  )
                })()}

                {/* Main Info Card (Legacy Support) */}
                {visionResults.main_info && (
                  <div className="vision-card">
                    <div className="vision-card-header">
                      <span>ℹ️</span>
                      <h3>Informations Principales</h3>
                    </div>
                    <div className="vision-card-body">
                      {visionResults.main_info.indications && visionResults.main_info.indications.length > 0 && (
                        <div className="info-section">
                          <span className="vision-label">Indications</span>
                          <ul className="vision-list">
                            {visionResults.main_info.indications.map((ind, i) => (
                              <li key={i}>{ind}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {visionResults.main_info.warnings && visionResults.main_info.warnings.length > 0 && (
                        <div className="info-section warning-section">
                          <span className="vision-label">Attention</span>
                          <ul className="vision-list warning-list">
                            {visionResults.main_info.warnings.map((warn, i) => (
                              <li key={i}>{warn}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>

              {/* Safety Note from analysis if available */}
              {(visionResults.analysis?.safety_summary || visionResults.safety_note) && (
                <div className="safety-banner">
                  <span className="safety-icon">⚠️</span>
                  <p>{visionResults.analysis?.safety_summary || visionResults.safety_note}</p>
                </div>
              )}
            </div>
          ) : (
            <div className="results-container">
              <button className="btn-reset" onClick={handleReset}>
                ← Nouvelle analyse
              </button>

              {ocrResult && (
                <div className="ocr-result-banner">
                  <span>📷</span>
                  <div>
                    <strong>Extraction OCR</strong>
                    <p>{ocrResult.word_count || 0} mots extraits · confiance {Math.round((ocrResult.confidence || 0) * 100)} %</p>
                  </div>
                </div>
              )}

              {/* Closest Medical Match Card - Now handled in ResultCards component */}

              <div className="results-grid">
                <div className="results-left">
                  <EntityHighlighter
                    text={inputText}
                    entities={results.entities}
                  />
                </div>

                <div className="results-right">
                  <ResultCards results={results} />
                  <InsightsPanel insights={results.nlp_insights} />
                </div>
              </div>

              {results.safety_summary && (
                <div className="safety-banner">
                  <span className="safety-icon">⚠️</span>
                  <p>{results.safety_summary}</p>
                </div>
              )}
            </div>
          )}
          </>}
          </div>
        </div>
      </main>

      <footer className="footer">
        <p>
          <strong>Avertissement :</strong> cet outil extrait des informations à titre indicatif.
          Consultez toujours un professionnel de santé pour un avis médical.
        </p>
      </footer>
    </div>
  )
}

export default App
