function InsightsPanel({ insights }) {
    const {
        entity_count = 0,
        section_count = 0,
        warning_count = 0,
        critical_warning_count = 0,
        high_warning_count = 0,
        dosage_instruction_count = 0,
        has_pediatric_dosing = false,
        has_maximum_limit = false,
        confidence_level = 0,
    } = insights || {}

    const confidencePercent = Math.round(confidence_level * 100)

    return (
        <section className="insights-panel">
            <div className="insights-header">
                <span>📊</span>
                <h3 className="insights-title">NLP Insights</h3>
            </div>

            <div className="insights-grid">
                <div className="insight-item">
                    <div className="insight-value">{entity_count}</div>
                    <div className="insight-label">Entities Found</div>
                </div>

                <div className="insight-item">
                    <div className="insight-value">{section_count}</div>
                    <div className="insight-label">Sections Identified</div>
                </div>

                <div className="insight-item">
                    <div className="insight-value">{warning_count}</div>
                    <div className="insight-label">Warnings Detected</div>
                </div>

                <div className="insight-item">
                    <div className="insight-value">
                        {critical_warning_count + high_warning_count}
                    </div>
                    <div className="insight-label">Critical/High Alerts</div>
                </div>

                <div className="insight-item">
                    <div className="insight-value">{dosage_instruction_count}</div>
                    <div className="insight-label">Dosage Instructions</div>
                </div>

                <div className="insight-item">
                    <div className="insight-value">
                        {has_pediatric_dosing ? '✓' : '—'}
                    </div>
                    <div className="insight-label">Pediatric Dosing</div>
                </div>
            </div>

            <div className="confidence-bar">
                <div className="confidence-label">
                    <span>Overall Confidence</span>
                    <span>{confidencePercent}%</span>
                </div>
                <div className="confidence-track">
                    <div
                        className="confidence-fill"
                        style={{ width: `${confidencePercent}%` }}
                    />
                </div>
            </div>

            {has_maximum_limit && (
                <div style={{
                    marginTop: '1rem',
                    padding: '0.5rem',
                    background: 'rgba(245, 158, 11, 0.1)',
                    borderRadius: '6px',
                    fontSize: '0.85rem',
                    color: '#f59e0b'
                }}>
                    ⚠️ Maximum dosage limit detected
                </div>
            )}
        </section>
    )
}

export default InsightsPanel
