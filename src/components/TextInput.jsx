import { useState, useEffect } from 'react'

function TextInput({ onAnalyze, isLoading, apiBase }) {
    const [text, setText] = useState('')
    const [samples, setSamples] = useState([])
    const [selectedSample, setSelectedSample] = useState('')

    // Fetch available samples on mount
    useEffect(() => {
        const fetchSamples = async () => {
            try {
                const response = await fetch(`${apiBase}/samples`)
                if (response.ok) {
                    const data = await response.json()
                    setSamples(data.samples)
                }
            } catch (error) {
                console.log('Could not fetch samples:', error)
            }
        }
        fetchSamples()
    }, [apiBase])

    // Load sample text when selection changes
    useEffect(() => {
        if (selectedSample) {
            const loadSample = async () => {
                try {
                    const response = await fetch(`${apiBase}/samples/${selectedSample}`)
                    if (response.ok) {
                        const data = await response.json()
                        setText(data.text)
                    }
                } catch (error) {
                    console.log('Could not load sample:', error)
                }
            }
            loadSample()
        }
    }, [selectedSample, apiBase])

    const handleSubmit = (e) => {
        e.preventDefault()
        if (text.trim() && !isLoading) {
            onAnalyze(text)
        }
    }

    const handleFileUpload = async (e) => {
        const file = e.target.files[0]
        if (file) {
            const content = await file.text()
            setText(content)
        }
    }

    return (
        <section className="text-input-section">
            <form onSubmit={handleSubmit} className="text-input-card">
                <div className="text-input-header">
                    <h2>📄 Analyser un texte d’emballage</h2>

                    {samples.length > 0 && (
                        <div className="sample-selector">
                        <label htmlFor="sample-select">Essayer un exemple :</label>
                            <select
                                id="sample-select"
                                value={selectedSample}
                                onChange={(e) => setSelectedSample(e.target.value)}
                            >
                                <option value="">Sélectionner un exemple…</option>
                                {samples.map((sample) => (
                                    <option key={sample.id} value={sample.id}>
                                        {sample.name}
                                    </option>
                                ))}
                            </select>
                        </div>
                    )}
                </div>

                <div className="text-area-wrapper">
                    <textarea
                        className="text-area"
                        value={text}
                        onChange={(e) => setText(e.target.value)}
                        placeholder={`Collez ici le texte OCR de l’emballage du médicament…

Exemple :
DOLIPRANE 500 mg comprimé
Paracétamolum
Adultes et enfants de plus de 27 kg
Posologie: 1 comprimé toutes les 6 heures
Ne pas dépasser 4g par jour
Contre-indiqué en cas d'allergie au paracétamol`}
                        disabled={isLoading}
                    />
                    <span className="char-count">{text.length} caractères</span>
                </div>

                <div className="text-input-actions">
                    <div className="file-upload">
                        <label className="file-upload-label" htmlFor="file-input">
                            📁 Importer un fichier .txt
                        </label>
                        <input
                            id="file-input"
                            type="file"
                            accept=".txt"
                            onChange={handleFileUpload}
                            disabled={isLoading}
                        />
                    </div>

                    <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={isLoading || text.trim().length < 10}
                    >
                        {isLoading ? (
                            <>
                                <span className="spinner">⏳</span>
                                Analyse en cours…
                            </>
                        ) : (
                            <>
                                🔍 Analyser le texte
                            </>
                        )}
                    </button>
                </div>
            </form>
        </section>
    )
}

export default TextInput
