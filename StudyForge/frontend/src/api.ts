const API_BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api'

export async function getHealth(): Promise<{ status: string; service: string }> {
  const response = await fetch(`${API_BASE}/health`)
  if (!response.ok) throw new Error('Backend is unavailable')
  return response.json()
}

export async function getProviderSettings(): Promise<{ primary_provider: string; fallback_providers: string[]; allow_paid_fallback: boolean }> {
  const response = await fetch(`${API_BASE}/ai/settings`)
  if (!response.ok) throw new Error('Provider settings are unavailable')
  return response.json()
}
