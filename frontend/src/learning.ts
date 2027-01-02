import { API_BASE } from './api'
export async function request<T>(
  path: string,
  body?: unknown,
  method = body === undefined ? 'GET' : 'POST',
): Promise<T> {
  const response = await fetch(API_BASE + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json()
  if (!response.ok)
    throw Error(typeof data.detail === 'string' ? data.detail : (data.detail?.[0]?.msg ?? 'Request failed'))
  return data
}
export type Policy = {
  primary_provider: string
  fallback_providers: string[]
  task_routes: Record<string, string>
  enabled: string[]
  models: Record<string, string>
  allow_paid_fallback: boolean
  rates: Record<string, number>
  request_limit: number
  usd_limit: number
  context_limit: number
  output_limit: number
  request_timeout_seconds: number
  max_retries: number
}
export type Settings = Policy & {
  providers: { provider: string; operational: boolean; detail: string }[]
  requests: number
  reserved: number
  tasks: string[]
}
export type Usage = {
  provider: string
  model: string
  task: string
  status: string
  created_at: string
  total_tokens: number | null
  estimated_cost: number | null
  reserved: number
  retry: number
  fallback: boolean
  latency_ms: number
}
export type Consent = { authorize: string[]; provider?: string; regenerate?: boolean }
export function toggle(values: string[], v: string) {
  return values.includes(v) ? values.filter((x) => x !== v) : [...values, v]
}
