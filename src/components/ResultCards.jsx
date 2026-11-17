function ResultCards({ results }) {
    const { product, purpose, instructions, warnings, storage, closest_medical_match } = results
    
    // Get detailed info from closest match if available
    const detailedInfo = closest_medical_match?.detailed_info
    
    // Use detailed_info if available, otherwise use regular results
    const finalInstructions = detailedInfo?.instructions || instructions
    const finalWarnings = detailedInfo?.warnings || warnings
    const finalStorage = detailedInfo?.storage || storage
    const finalProduct = detailedInfo?.product ? {
        ...product,
        ...detailedInfo.product,
        strength: detailedInfo.product.strength || product.strength
    } : product

    return (
        <div className="result-cards">
            {/* Closest Match Card - Prominent */}
            {closest_medical_match && (
                <div className="result-card match-card">
                    <div className="result-card-header">
                        <span className="result-card-icon">🎯</span>
                        <h4 className="result-card-title">Correspondance Médicale</h4>
                        {closest_medical_match.category && (
                            <span className="category-badge">{closest_medical_match.category}</span>
                        )}
                        {closest_medical_match.confidence > 0 && (
                            <span className="result-card-confidence">
                                {Math.round(closest_medical_match.confidence * 100)}% confiance
                            </span>
                        )}
                    </div>
                    <div className="result-card-body">
                        <div className="result-item main">
                            <span className="result-label">Produit Standard</span>
                            <span className="result-value large">{closest_medical_match.name}</span>
                        </div>
                        {closest_medical_match.description && (
                            <div className="match-description">
                                <p>{closest_medical_match.description}</p>
                            </div>
                        )}
                        {closest_medical_match.brand && (
                            <div className="result-item">
                                <span className="result-label">Marque</span>
                                <span className="result-value">{closest_medical_match.brand}</span>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Product Card */}
            <div className="result-card">
                <div className="result-card-header">
                    <span className="result-card-icon">💊</span>
                    <h4 className="result-card-title">Détails du Produit</h4>
                    {finalProduct.confidence > 0 && (
                        <span className="result-card-confidence">
                            {Math.round(finalProduct.confidence * 100)}% confiance
                        </span>
                    )}
                </div>
                <div className="result-card-body">
                    {finalProduct.name && (
                        <div className="result-item">
                            <span className="result-label">Nom</span>
                            <span className="result-value highlight">{finalProduct.name}</span>
                        </div>
                    )}
                    {finalProduct.active_ingredient && (
                        <div className="result-item">
                            <span className="result-label">Substance Active</span>
                            <span className="result-value">{finalProduct.active_ingredient}</span>
                        </div>
                    )}
                    {(finalProduct.strength || finalProduct.dosage) && (
                        <div className="result-item">
                            <span className="result-label">Dosage</span>
                            <span className="result-value">{finalProduct.strength || finalProduct.dosage}</span>
                        </div>
                    )}
                    {finalProduct.form && (
                        <div className="result-item">
                            <span className="result-label">Forme</span>
                            <span className="result-value">{finalProduct.form}</span>
                        </div>
                    )}
                </div>
            </div>

            {/* Purpose Card */}
            {(purpose.category || purpose.description) && (
                <div className="result-card">
                    <div className="result-card-header">
                        <span className="result-card-icon">🎯</span>
                        <h4 className="result-card-title">Indications</h4>
                    </div>
                    <div className="result-card-body">
                        {purpose.category && (
                            <div className="result-item">
                                <span className="result-label">Catégorie</span>
                                <span className="result-value">
                                    {purpose.category.replace(/_/g, ' ')}
                                </span>
                            </div>
                        )}
                        {purpose.description && (
                            <div className="result-item">
                                <span className="result-label">Description</span>
                                <span className="result-value">{purpose.description}</span>
                            </div>
                        )}
                        {purpose.indications && purpose.indications.length > 0 && (
                            <div className="info-section">
                                <span className="result-label">Indications Principales</span>
                                <ul className="result-list">
                                    {purpose.indications.map((ind, i) => (
                                        <li key={i}>{ind}</li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Instructions Card */}
            {finalInstructions && (
                <div className="result-card">
                    <div className="result-card-header">
                        <span className="result-card-icon">💊</span>
                        <h4 className="result-card-title">Instructions d'Utilisation</h4>
                        {finalInstructions.confidence > 0 && (
                            <span className="result-card-confidence">
                                {Math.round(finalInstructions.confidence * 100)}% confiance
                            </span>
                        )}
                    </div>
                    <div className="result-card-body">
                        {finalInstructions.dosage && (
                            <div className="result-item">
                                <span className="result-label">Dosage</span>
                                <span className="result-value">{finalInstructions.dosage}</span>
                            </div>
                        )}
                        {finalInstructions.frequency && (
                            <div className="result-item">
                                <span className="result-label">Fréquence</span>
                                <span className="result-value">{finalInstructions.frequency}</span>
                            </div>
                        )}
                        {finalInstructions.max_daily && (
                            <div className="result-item">
                                <span className="result-label">Maximum Journalier</span>
                                <span className="result-value">{finalInstructions.max_daily}</span>
                            </div>
                        )}
                        {finalInstructions.duration && (
                            <div className="result-item">
                                <span className="result-label">Durée</span>
                                <span className="result-value">{finalInstructions.duration}</span>
                            </div>
                        )}
                        {finalInstructions.administration && (
                            <div className="result-item">
                                <span className="result-label">Voie d'Administration</span>
                                <span className="result-value">{finalInstructions.administration}</span>
                            </div>
                        )}
                        {finalInstructions.special_instructions && finalInstructions.special_instructions.length > 0 && (
                            <div className="info-section">
                                <span className="result-label">Instructions Spéciales</span>
                                <ul className="result-list">
                                    {finalInstructions.special_instructions.map((inst, i) => (
                                        <li key={i}>{inst}</li>
                                    ))}
                                </ul>
                            </div>
                        )}
                        {finalInstructions.age_specific && finalInstructions.age_specific.length > 0 && (
                            <div className="info-section">
                                <span className="result-label">Dosage par Âge</span>
                                <ul className="result-list">
                                    {finalInstructions.age_specific.map((age, i) => (
                                        <li key={i}>
                                            {age.group}: {age.dosage} {age.age_range && `(${age.age_range})`}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Warnings Card */}
            {finalWarnings && finalWarnings.length > 0 && (
                <div className="result-card warnings-card">
                    <div className="result-card-header">
                        <span className="result-card-icon">⚠️</span>
                        <h4 className="result-card-title">Avertissements ({finalWarnings.length})</h4>
                    </div>
                    <div className="result-card-body">
                        <ul className="result-list warning-list">
                            {finalWarnings.map((warning, index) => {
                                const severity = warning.severity || warning.type || 'medium'
                                const severityClass = severity.toLowerCase()
                                return (
                                    <li key={index} className={`warning-item ${severityClass}`}>
                                        <span className={`severity-badge ${severityClass}`}>
                                            {severity === 'critical' ? '🔴' : severity === 'high' ? '🟠' : severity === 'medium' ? '🟡' : '🔵'}
                                            {severity.toUpperCase()}
                                        </span>
                                        <span className="warning-text">{warning.text || warning}</span>
                                    </li>
                                )
                            })}
                        </ul>
                    </div>
                </div>
            )}

            {/* Storage Card */}
            {finalStorage && (finalStorage.conditions || finalStorage.temperature || finalStorage.expiration) && (
                <div className="result-card">
                    <div className="result-card-header">
                        <span className="result-card-icon">📦</span>
                        <h4 className="result-card-title">Conservation</h4>
                    </div>
                    <div className="result-card-body">
                        {finalStorage.conditions && (
                            <div className="result-item">
                                <span className="result-label">Conditions</span>
                                <span className="result-value">{finalStorage.conditions}</span>
                            </div>
                        )}
                        {finalStorage.temperature && (
                            <div className="result-item">
                                <span className="result-label">Température</span>
                                <span className="result-value">{finalStorage.temperature}</span>
                            </div>
                        )}
                        {finalStorage.expiration && (
                            <div className="result-item">
                                <span className="result-label">Expiration</span>
                                <span className="result-value">{finalStorage.expiration}</span>
                            </div>
                        )}
                        {finalStorage.special_requirements && finalStorage.special_requirements.length > 0 && (
                            <div className="info-section">
                                <span className="result-label">Exigences Spéciales</span>
                                <ul className="result-list">
                                    {finalStorage.special_requirements.map((req, i) => (
                                        <li key={i}>{req}</li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    )
}

export default ResultCards
