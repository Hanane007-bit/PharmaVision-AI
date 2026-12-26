function EntityHighlighter({ text, entities }) {
    // Group entities by type for the legend
    const entityTypes = {
        drug_name: { label: 'Médicament', class: 'legend-drug' },
        active_ingredient: { label: 'Principe actif', class: 'legend-drug' },
        dosage_strength: { label: 'Dosage', class: 'legend-dosage' },
        form: { label: 'Forme', class: 'legend-dosage' },
        contraindication: { label: 'Avertissement', class: 'legend-warning' },
        overdose_warning: { label: 'Avertissement', class: 'legend-warning' },
        frequency: { label: 'Instruction', class: 'legend-instruction' },
        quantity: { label: 'Instruction', class: 'legend-instruction' },
    }

    // Create highlighted text
    const getHighlightedText = () => {
        if (!entities?.by_type || Object.keys(entities.by_type).length === 0) {
            return text
        }

        // Collect all entities with their positions
        const allEntities = []

        for (const [type, data] of Object.entries(entities.by_type)) {
            if (!entityTypes[type]) continue
            if (data.values) {
                for (const value of data.values) {
                    if (typeof value !== 'string' || !value) continue
                    // Find all occurrences of this value in the text
                    let startIndex = 0
                    const valueLower = value.toLowerCase()
                    const textLower = text.toLowerCase()

                    while (startIndex < text.length) {
                        const index = textLower.indexOf(valueLower, startIndex)
                        if (index === -1) break

                        allEntities.push({
                            type,
                            value: text.substring(index, index + value.length),
                            start: index,
                            end: index + value.length
                        })

                        startIndex = index + 1
                    }
                }
            }
        }

        // Sort by start position (reverse for building from end)
        allEntities.sort((a, b) => a.start - b.start)

        // Remove overlapping entities (keep first)
        const filtered = []
        let lastEnd = 0
        for (const entity of allEntities) {
            if (entity.start >= lastEnd) {
                filtered.push(entity)
                lastEnd = entity.end
            }
        }

        // Build highlighted text
        if (filtered.length === 0) {
            return text
        }

        const parts = []
        let lastIndex = 0

        for (const entity of filtered) {
            // Add text before this entity
            if (entity.start > lastIndex) {
                parts.push(text.substring(lastIndex, entity.start))
            }

            // Add highlighted entity
            parts.push(<span key={`${entity.start}-${entity.end}`} className={`entity-highlight entity-${entity.type}`}>{entity.value}</span>)

            lastIndex = entity.end
        }

        // Add remaining text
        if (lastIndex < text.length) {
            parts.push(text.substring(lastIndex))
        }

        return parts
    }

    // Get unique legend items
    const getLegendItems = () => {
        const seen = new Set()
        const items = []

        if (entities?.by_type) {
            for (const type of Object.keys(entities.by_type)) {
                if (entityTypes[type] && !seen.has(entityTypes[type].label)) {
                    seen.add(entityTypes[type].label)
                    items.push({
                        label: entityTypes[type].label,
                        class: entityTypes[type].class
                    })
                }
            }
        }

        return items
    }

    return (
        <section className="entity-highlighter">
            <div className="highlighter-header">
                <h3 className="highlighter-title">📝 Texte analysé et informations repérées</h3>

                <div className="entity-legend">
                    {getLegendItems().map((item, index) => (
                        <div key={index} className="legend-item">
                            <span className={`legend-color ${item.class}`}></span>
                            <span>{item.label}</span>
                        </div>
                    ))}
                </div>
            </div>

            <div className="highlighted-text">{getHighlightedText()}</div>
        </section>
    )
}

export default EntityHighlighter
