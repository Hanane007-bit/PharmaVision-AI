import { useEffect, useState } from 'react'
import TextInput from './components/TextInput'
import CameraCapture from './components/CameraCapture'
import ResultCards from './components/ResultCards'
import EntityHighlighter from './components/EntityHighlighter'
import MedicationCatalog from './components/MedicationCatalog'
import UserProfile from './components/UserProfile'
import PrescriptionImport from './components/PrescriptionImport'
import ActiveTreatments from './components/ActiveTreatments'
import RiskPrediction from './components/RiskPrediction'
import AdminPanel from './components/AdminPanel'
import MedicationCreate from './components/MedicationCreate'
import UserDashboard from './components/UserDashboard'
import ConsultationSummary from './components/ConsultationSummary'
import AnalysisHistory from './components/AnalysisHistory'
import Reminders from './components/Reminders'
import AccountSecurity from './components/AccountSecurity'
import HealthSafety from './components/HealthSafety'
import PatientSummary from './components/PatientSummary'
import DoctorWorkspace from './components/DoctorWorkspace'
import './App.css'

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

function App() {
  const [inputText, setInputText] = useState('')
  const [inputMode, setInputMode] = useState('text') // 'text' or 'camera'
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [results, setResults] = useState(null)
  const [visionResults, setVisionResults] = useState(null) // Vision recognition results
  const [error, setError] = useState(null)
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

  const handleLogout = async (serverRevoked = false) => {
    if (serverRevoked !== true && authToken) {
      try {
        const response = await fetch(`${API_BASE}/auth/logout`, { method: 'POST', headers: { Authorization: `Bearer ${authToken}` } })
        if (!response.ok && response.status !== 401) throw new Error('Déconnexion serveur impossible')
      } catch {
        window.alert('Déconnexion locale effectuée, mais la session serveur n’a pas pu être révoquée. Réessayez après vous être reconnecté(e).')
      }
    }
    localStorage.removeItem('pharmavision_token')
    setAuthToken('')
    setCurrentUser(null)
    setActivePage('dashboard')
  }

  if (!authChecked) return <div className="app auth-loading"><p>Vérification de votre session…</p></div>

  if (!authToken) return <div className="app auth-gate">
    <main className="main"><div className="container"><UserProfile apiBase={API_BASE} onAuthenticated={handleAuthenticated} /></div></main>
  </div>

  if (currentUser?.role === 'doctor') return <DoctorWorkspace user={currentUser} apiBase={API_BASE} token={authToken} onLogout={handleLogout} />

  const handleAnalyze = async (text) => {
    setInputText(text)
    setIsAnalyzing(true)
    setError(null)
    setResults(null)
    setOcrResult(null)

    try {
      const response = await fetch(`${API_BASE}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${authToken}` },
        body: JSON.stringify({ text, use_llm: true }),
      })

      if (!response.ok) throw new Error(`Échec de l’analyse : ${response.statusText}`)

      const data = await response.json()
      setResults(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleImageCapture = async (base64Image) => {
    setIsAnalyzing(true)
    setError(null)
    setResults(null)
    setOcrResult(null)

    try {
      const response = await fetch(`${API_BASE}/ocr`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image: base64Image, use_llm: true }),
      })

      if (!response.ok) {
        throw new Error('La lecture de l’image est indisponible. Réessayez plus tard ou saisissez le texte.')
      }

      const data = await response.json()

      if (data.ocr_result) {
        setOcrResult(data.ocr_result)
        setInputText(data.ocr_result.text || '')
      }

      if (data.analysis) {
        setResults(data.analysis)
      } else {
        setError(data.message || 'Aucun texte n’a pu être extrait de l’image')
      }
    } catch (err) {
      setError(err.message)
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

    try {
      const response = await fetch(`${API_BASE}/recognize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image: base64Image }),
      })

      if (!response.ok) {
        throw new Error('La reconnaissance de l’image est indisponible. Réessayez plus tard ou saisissez le texte.')
      }

      const data = await response.json()
      setVisionResults(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleReset = () => {
    setInputText('')
    setResults(null)
    setVisionResults(null)
    setError(null)
    setOcrResult(null)
  }

  return (
    <div className={`app workspace-theme ${currentUser?.role === 'admin' ? 'admin-app' : 'patient-app'}`}>
      <header className="header authenticated-header">
        <div className="header-content">
          <div className="logo">
            <h1>PharmaVision-AI</h1>
          </div>
          <p className="subtitle">Analyse intelligente des emballages de médicaments</p>
          <button className={`sidebar-toggle ${sidebarOpen ? 'open' : ''}`} onClick={() => setSidebarOpen(open => !open)} aria-expanded={sidebarOpen} aria-label={sidebarOpen ? 'Masquer le menu' : 'Afficher le menu'} title={sidebarOpen ? 'Masquer le menu' : 'Afficher le menu'}>
            <span></span><span></span><span></span>
          </button>
          <button className="header-logout" onClick={handleLogout}>Déconnexion</button>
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
              </> : <>
              <button className={activePage === 'dashboard' ? 'active' : ''} onClick={() => setActivePage('dashboard')}>Tableau de bord</button>
              <button className={activePage === 'analyze' ? 'active' : ''} onClick={() => setActivePage('analyze')}>Identifier un médicament</button>
              <button className={activePage === 'analysis-history' ? 'active' : ''} onClick={() => setActivePage('analysis-history')}>Historique des recherches</button>
              <button className={activePage === 'reminders' ? 'active' : ''} onClick={() => setActivePage('reminders')}>Horaires enregistrés</button>
              <button className={activePage === 'profile' ? 'active' : ''} onClick={() => setActivePage('profile')}>Mon dossier</button>
              <button className={activePage === 'prescriptions' ? 'active' : ''} onClick={() => setActivePage('prescriptions')}>Ordonnances</button>
              <button className={activePage === 'treatments' ? 'active' : ''} onClick={() => setActivePage('treatments')}>Traitements</button>
              <button className={activePage === 'consultation-summary' ? 'active' : ''} onClick={() => setActivePage('consultation-summary')}>Récapitulatif de consultation</button>
              <button className={activePage === 'health-safety' ? 'active' : ''} onClick={() => setActivePage('health-safety')}>Vigilance thérapeutique</button>
              <button className={activePage === 'account' ? 'active' : ''} onClick={() => setActivePage('account')}>Mon profil</button>
              </>}
            </nav>
          </aside>
          <div className="container workspace-content">
          {currentUser && currentUser.role !== 'admin' && activePage !== 'dashboard' && <PatientSummary apiBase={API_BASE} token={authToken} user={currentUser} activePage={activePage} onOpenProfile={() => setActivePage('profile')} />}
          {activePage === 'admin' && currentUser?.role === 'admin' ? <AdminPanel apiBase={API_BASE} currentUser={currentUser} /> : activePage === 'add-medication' && currentUser?.role === 'admin' ? <MedicationCreate apiBase={API_BASE} onCreated={() => setActivePage('catalogue')} /> : activePage === 'risk' && currentUser?.role === 'admin' ? <RiskPrediction apiBase={API_BASE} /> : activePage === 'dashboard' && currentUser?.role !== 'admin' ? <UserDashboard apiBase={API_BASE} user={currentUser} onNavigate={setActivePage} /> : activePage === 'analysis-history' ? <AnalysisHistory apiBase={API_BASE} onAnalyze={() => setActivePage('analyze')} /> : activePage === 'reminders' ? <Reminders apiBase={API_BASE} /> : activePage === 'consultation-summary' ? <ConsultationSummary apiBase={API_BASE} onNavigate={setActivePage} /> : activePage === 'account' ? <AccountSecurity apiBase={API_BASE} onLogout={handleLogout} user={currentUser} /> : activePage === 'health-safety' ? <HealthSafety apiBase={API_BASE} onNavigate={setActivePage} /> : activePage === 'catalogue' && currentUser?.role === 'admin' ? <MedicationCatalog apiBase={API_BASE} isAdmin /> : activePage === 'profile' ? <UserProfile apiBase={API_BASE} /> : activePage === 'prescriptions' ? <PrescriptionImport apiBase={API_BASE} /> : activePage === 'treatments' ? <ActiveTreatments apiBase={API_BASE} /> : <>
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

              {isAnalyzing && <div className="profile-notice" role="status">Analyse en cours…</div>}

              {error && (
                <div className="error-message">
                  <span className="error-icon">⚠️</span>
                  <p>{error}</p>
                  <p className="error-hint">
                    {inputMode === 'camera'
                      ? 'Essayez une image plus nette ou saisissez le texte.'
                      : 'Réessayez dans quelques instants.'}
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
                  <strong>Résultat de la lecture de l’image</strong>
                  <p>
                    {visionResults.recognized
                      ? 'Médicament possiblement détecté — à vérifier'
                      : '⚠️ Non reconnu comme médicament'}
                  </p>
                </div>
              </div>

              <div className="profile-notice"><strong>Résultat à vérifier :</strong> comparez le nom, la substance active, le dosage et la forme avec l’emballage. Les posologies ne sont pas affichées ici ; demandez conseil à un professionnel.</div>

              <div className="vision-results-grid">
                {/* Closest Match Card - NEW & PROMINENT */}
                {visionResults.closest_medical_match && (
                  <div className="vision-card match-card">
                    <div className="vision-card-header">
                      <span>🎯</span>
                      <h3>Correspondance possible à vérifier</h3>
                      {visionResults.closest_medical_match.category && (
                        <span className="category-badge">{visionResults.closest_medical_match.category}</span>
                      )}
                    </div>
                    <div className="vision-card-body">
                      <div className="vision-item main">
                        <span className="vision-label">Produit suggéré</span>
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
                    <strong>Texte lu sur l’image</strong>
                    <p>{ocrResult.word_count || 0} mots extraits · Vérifiez le texte avec l’emballage.</p>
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
