import { useEffect, useState } from 'react'

function UserDashboard({ apiBase, user, onNavigate }) {
  const [data, setData] = useState({ profile: null, treatments: [], prescriptions: [] })
  useEffect(() => {
    const headers = { Authorization: `Bearer ${localStorage.getItem('pharmavision_token') || ''}` }
    Promise.all([fetch(`${apiBase}/profile`, { headers }), fetch(`${apiBase}/active-treatments`, { headers }), fetch(`${apiBase}/prescriptions`, { headers })])
      .then(async responses => {
        const [profile, treatments, prescriptions] = await Promise.all(responses.map(response => response.ok ? response.json() : null))
        setData({ profile, treatments: treatments || [], prescriptions: prescriptions || [] })
      }).catch(() => {})
  }, [apiBase])
  const profileComplete = data.profile && (data.profile.allergies?.length || data.profile.chronic_conditions?.length || data.profile.current_treatments?.length)
  return <section className="user-dashboard">
    <div className="dashboard-welcome"><p className="eyebrow">Espace personnel</p><h2>Bonjour {user?.full_name || ''}</h2><p>Retrouvez vos informations de santé et vos outils de suivi médicamenteux.</p></div>
    <section className="user-summary"><article><span>Traitements actifs</span><strong>{data.treatments.length}</strong><button onClick={() => onNavigate('treatments')}>Gérer mes traitements</button></article><article><span>Ordonnances</span><strong>{data.prescriptions.length}</strong><button onClick={() => onNavigate('prescriptions')}>Voir mes ordonnances</button></article><article><span>Dossier de santé</span><strong>{profileComplete ? 'Prêt' : 'À compléter'}</strong><button onClick={() => onNavigate('profile')}>{profileComplete ? 'Mettre à jour' : 'Compléter mon dossier'}</button></article></section>
    <section className="dashboard-actions"><h3>Que souhaitez-vous faire ?</h3><div><button onClick={() => onNavigate('analyze')}><span>🔎</span><strong>Analyser un médicament</strong><small>Saisissez un texte, importez une image ou utilisez la caméra.</small></button><button onClick={() => onNavigate('health-safety')}><span>⚠️</span><strong>Vérifier ma sécurité</strong><small>Consultez les alertes et repères liés à vos traitements déclarés.</small></button><button onClick={() => onNavigate('prescriptions')}><span>📄</span><strong>Ajouter une ordonnance</strong><small>Importez une photo ou le texte de votre ordonnance.</small></button></div></section>
    <p className="dashboard-note">PharmaVision-AI fournit des informations d’aide et ne remplace jamais un médecin ou un pharmacien.</p>
  </section>
}

export default UserDashboard
