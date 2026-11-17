function ProcessingDashboard({ steps, isComplete }) {
    const getStepIcon = (status) => {
        switch (status) {
            case 'completed':
                return '✓'
            case 'running':
                return '◉'
            case 'error':
                return '✗'
            default:
                return '○'
        }
    }

    return (
        <section className="processing-dashboard">
            <div className="processing-card">
                <h3 className="processing-title">
                    {isComplete ? '✅ Analysis Complete' : '⚙️ Processing NLP Pipeline...'}
                </h3>

                <div className="processing-steps">
                    {steps.map((step, index) => (
                        <div
                            key={index}
                            className={`processing-step step-${step.status}`}
                        >
                            <span className="step-icon">
                                {getStepIcon(step.status)}
                            </span>
                            <span className="step-name">{step.name}</span>
                        </div>
                    ))}
                </div>
            </div>
        </section>
    )
}

export default ProcessingDashboard
