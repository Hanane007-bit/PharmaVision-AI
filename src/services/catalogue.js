export async function loadMedications(apiBase, token) {
  const response = await fetch(`${apiBase}/medications?limit=1000`, {
    headers: { Authorization: `Bearer ${token || ''}` },
  })
  if (response.status === 401) throw new Error('Votre session a expiré. Reconnectez-vous pour accéder au catalogue.')
  if (response.status === 403) throw new Error('L’accès au catalogue est réservé aux administrateurs.')
  if (!response.ok) throw new Error('Impossible de charger le catalogue. Réessayez dans quelques instants.')
  return response.json()
}
