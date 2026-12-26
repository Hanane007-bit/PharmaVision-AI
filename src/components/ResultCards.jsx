function ResultCards({ results }) {
    const { product, purpose, warnings, storage, closest_medical_match } = results
    
    // Get detailed info from closest match if available
    const detailedInfo = closest_medical_match?.detailed_info
    
    // Use detailed_info if available, otherwise use regular results
    const finalWarnings = detailedInfo?.warnings || warnings
    const finalStorage = detailedInfo?.storage || storage
    const finalProduct = product

    return (
        <div className="result-cards">
            <div className="profile-notice"><strong>Résultat à vérifier :</strong> la correspondance peut être erronée. Comparez le nom, la substance, le dosage et la forme avec l’emballage et demandez conseil à un professionnel. Les posologies ne sont pas affichées ici.</div>
            {/* Closest Match Card - Prominent */}
            {closest_medical_match && (
                <div className="result-card match-card">
                    <div className="result-card-header">
                        <span className="result-card-icon">🎯</span>
                        <h4 className="result-card-title">Correspondance possible à vérifier</h4>
                        {closest_medical_match.category && (
                            <span className="category-badge">{closest_medical_match.category}</span>
                        )}
                    </div>
                    <div className="result-card-body">
                        <div className="result-item main">
                            <span className="result-label">Produit suggéré</span>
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
