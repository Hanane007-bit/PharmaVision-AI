export default function AlertExplanation({ alert }) {
  return <div className="alert-explanation"><p><strong>Éléments concernés :</strong> {alert.medications?.join(' · ') || 'Non précisés'}</p><p><strong>Déclenchement :</strong> {alert.trigger || 'Détail indisponible pour cette règle.'}</p><p><strong>Source :</strong> {alert.source || 'Source de la règle indisponible ; validation clinique non établie.'}</p><p><strong>Limites :</strong> {alert.limitations || 'Couverture limitée ; une vérification professionnelle reste nécessaire.'}</p></div>
}
