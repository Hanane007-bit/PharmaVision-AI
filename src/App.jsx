import { useState } from 'react'
import TextInput from './components/TextInput'
import CameraCapture from './components/CameraCapture'
import ProcessingDashboard from './components/ProcessingDashboard'
import ResultCards from './components/ResultCards'
import EntityHighlighter from './components/EntityHighlighter'
import InsightsPanel from './components/InsightsPanel'
import './App.css'

const API_BASE = 'http://localhost:8000/api'

function App() {
  const [inputText, setInputText] = useState('')
  const [inputMode, setInputMode] = useState('text') // 'text' or 'camera'
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [results, setResults] = useState(null)
  const [visionResults, setVisionResults] = useState(null) // Vision recognition results
  const [error, setError] = useState(null)
  const [processingSteps, setProcessingSteps] = useState([])
  const [ocrResult, setOcrResult] = useState(null)

  const handleAnalyze = async (text) => {
    setInputText(text)
    setIsAnalyzing(true)
    setError(null)
    setResults(null)
    setOcrResult(null)

    // Initialize processing steps
    const steps = [
      { name: 'Text Preprocessing', status: 'pending' },
      { name: 'Entity Extraction', status: 'pending' },
      { name: 'Section Classification', status: 'pending' },
      { name: 'Dosage Parsing', status: 'pending' },
      { name: 'Warning Detection', status: 'pending' },
      { name: 'LLM Analysis', status: 'pending' },
      { name: 'Output Generation', status: 'pending' },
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
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, use_llm: true }),
      })

      if (!response.ok) throw new Error(`Analysis failed: ${response.statusText}`)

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
      { name: 'Image Processing', status: 'running' },
      { name: 'OCR Text Extraction', status: 'pending' },
      { name: 'Text Preprocessing', status: 'pending' },
      { name: 'Entity Extraction', status: 'pending' },
      { name: 'Section Classification', status: 'pending' },
      { name: 'Dosage Parsing', status: 'pending' },
      { name: 'Warning Detection', status: 'pending' },
      { name: 'Output Generation', status: 'pending' },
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
        throw new Error(errData.detail || 'OCR analysis failed')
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
        setError(data.message || 'No text could be extracted from the image')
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
      { name: 'Image Processing', status: 'running' },
      { name: 'Vision AI Analysis', status: 'pending' },
      { name: 'Product Recognition', status: 'pending' },
      { name: 'Information Extraction', status: 'pending' },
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
        throw new Error(errData.detail || 'Vision recognition failed')
      }

      const data = await response.json()
      console.log('Vision Results Data:', data) // Debug log
      console.log('Has instructions:', !!data.instructions)
      console.log('Has warnings:', !!data.warnings)
      console.log('Has storage:', !!data.storage)
      console.log('Has detailed_info:', !!data.detailed_info)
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
            <span className="logo-icon">💊</span>
            <h1>Smart MedCover Assistant</h1>
          </div>
          <p className="subtitle">NLP-powered medical packaging analyzer</p>
        </div>
      </header>

      <main className="main">
        <div className="container">
          {!results && !visionResults ? (
            <>
              {/* Input Mode Tabs */}
              <div className="input-mode-tabs">
                <button
                  className={`tab-btn ${inputMode === 'text' ? 'active' : ''}`}
                  onClick={() => setInputMode('text')}
                >
                  📝 Paste Text
                </button>
                <button
                  className={`tab-btn ${inputMode === 'camera' ? 'active' : ''}`}
                  onClick={() => setInputMode('camera')}
                >
                  📷 Use Camera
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
                      : 'Make sure the backend server is running on port 8000'}
                  </p>
                </div>
              )}
            </>
          ) : visionResults ? (
            <div className="results-container">
              <button className="btn-reset" onClick={handleReset}>
                ← Analyze Another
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

              {/* Debug Info */}
              <div style={{padding: '10px', background: '#1a1f35', margin: '10px 0', borderRadius: '8px', fontSize: '12px', color: '#94a3b8'}}>
                <strong>Debug Info:</strong> 
                Instructions: {visionResults.instructions ? '✓' : '✗'} | 
                detailed_info: {visionResults.detailed_info ? '✓' : '✗'} | 
                Warnings: {visionResults.warnings?.length || 0} | 
                Storage: {visionResults.storage ? '✓' : '✗'} |
                Analysis: {visionResults.analysis ? '✓' : '✗'}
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
                ← Analyze Another
              </button>

              {ocrResult && (
                <div className="ocr-result-banner">
                  <span>📷</span>
                  <div>
                    <strong>OCR Extraction</strong>
                    <p>Extracted {ocrResult.word_count || 0} words with {Math.round((ocrResult.confidence || 0) * 100)}% confidence</p>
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
        </div>
      </main>

      <footer className="footer">
        <p>
          <strong>Disclaimer:</strong> This tool provides extracted information only.
          Always consult a healthcare professional for medical advice.
        </p>
      </footer>
    </div>
  )
}

export default App
