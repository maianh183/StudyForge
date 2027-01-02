import { useEffect, useState } from 'react'
import { request, toggle, type Settings, type Usage, type Consent } from './learning'
const names = ['mock', 'openai', 'gemini']
const choices = names.map((n) => <option key={n}>{n}</option>)

export function Sharing({ value, onChange }: { value: Consent; onChange: (c: Consent) => void }) {
  const [settings, set] = useState<Settings>()
  useEffect(() => {
    request<Settings>('/ai/settings')
      .then(set)
      .catch(() => set(undefined))
  }, [])
  return (
    <details className="card" open={Boolean(settings?.enabled?.length)}>
      <summary>
        Generation · {value.provider || settings?.primary_provider || 'workspace policy'} ·{' '}
        {value.authorize.length ? 'External usage authorized' : 'Local only'}
      </summary>
      <p>
        Long outlines can use up to 16 requests before retries. External providers may bill you and receive
        selected source text, prompts or answers. Authorization applies to actions here until you leave. Review
        limits in Settings.
      </p>
      <label>
        Provider{' '}
        <select
          value={value.provider ?? ''}
          onChange={(e) => onChange({ authorize: [], provider: e.target.value || undefined })}
        >
          <option value="">Task policy</option>
          {choices}
        </select>
      </label>
      <p>
        Task routes · {JSON.stringify(settings?.task_routes ?? {})} · Fallback priority ·{' '}
        {settings?.fallback_providers?.join(', ') || 'None'} · Paid fallback{' '}
        {settings?.allow_paid_fallback ? 'on' : 'off'}
      </p>
      {settings?.enabled?.map((n) => (
        <label key={n}>
          <input
            type="checkbox"
            checked={value.authorize.includes(n)}
            onChange={() => onChange({ ...value, authorize: toggle(value.authorize, n) })}
          />{' '}
          Allow sending data and paid requests to {n} ({settings.models[n]})
        </label>
      ))}
    </details>
  )
}

export default function AISettings() {
  const [s, set] = useState<Settings>()
  const [usage, history] = useState<Usage[]>([])
  const [message, say] = useState('')
  const [busy, lock] = useState(false)
  async function load() {
    const settings = await request<Settings>('/ai/settings')
    set(settings)
    if (settings.providers) history(await request('/ai/usage'))
  }
  useEffect(() => {
    load().catch((e) => say(e.message))
  }, [])
  if (!s) return <p>{message || 'Loading providers…'}</p>
  const { providers, tasks, requests, reserved, ...policy } = s
  async function apply(provider?: string) {
    if (
      provider &&
      !confirm('Save settings and send a test request to ' + provider + '? This may incur API charges.')
    )
      return
    lock(true)
    say('Saving…')
    try {
      await request('/ai/settings', policy, 'PUT')
      if (provider) await request('/ai/test', { provider, authorize: provider === 'mock' ? [] : [provider] })
      say(provider ? 'Test succeeded' : 'Settings saved')
    } catch (e) {
      say(String(e))
    } finally {
      await load().catch((e) => say(String(e)))
      lock(false)
    }
  }
  return (
    <div className="vocabulary">
      <section className="card">
        <h2>
          AI provider · <strong>{s.primary_provider}</strong>
        </h2>
        <p>
          Credentials stay in the backend environment. Limits apply to all external attempts across this workspace.
          Zero blocks usage.
        </p>
        <label>
          <input
            type="checkbox"
            checked={s.allow_paid_fallback}
            onChange={() => set({ ...s, allow_paid_fallback: !s.allow_paid_fallback })}
          />
          {s.allow_paid_fallback ? 'Paid fallback enabled' : 'Paid fallback off'}
        </label>
        {providers && (
          <>
            <div className="v-fields">
              <label>
                Default provider
                <select
                  value={s.primary_provider}
                  onChange={(e) => set({ ...s, primary_provider: e.target.value })}
                >
                  {choices}
                </select>
              </label>
              {(
                [
                  'request_limit',
                  'usd_limit',
                  'max_retries',
                  'context_limit',
                  'output_limit',
                  'request_timeout_seconds',
                ] as const
              ).map((k) => (
                <label key={k}>
                  {k.replace(/_/g, ' ')}
                  <input
                    type="number"
                    min={0}
                    value={s[k]}
                    onChange={(e) => set({ ...s, [k]: Number(e.target.value) })}
                  />
                </label>
              ))}
            </div>
            <p>Fallback order · {s.fallback_providers.join(' → ') || 'None'}</p>
            {names.map((n) => (
              <label key={n}>
                <input
                  type="checkbox"
                  checked={s.fallback_providers.includes(n)}
                  onChange={() => set({ ...s, fallback_providers: toggle(s.fallback_providers, n) })}
                />{' '}
                {n}{' '}
              </label>
            ))}
            <details>
              <summary>Task routing</summary>
              {tasks.map((t) => (
                <label key={t}>
                  {t}
                  <select
                    value={s.task_routes[t] ?? ''}
                    onChange={(e) => {
                      const task_routes = { ...s.task_routes }
                      if (e.target.value) task_routes[t] = e.target.value
                      else delete task_routes[t]
                      set({ ...s, task_routes })
                    }}
                  >
                    <option value="">Default</option>
                    {choices}
                  </select>
                </label>
              ))}
            </details>
            <p>
              Enter a conservative upper price in USD per million tokens for each model. Estimates can differ from
              actual bills. Changing models clears the rate.
            </p>
            {providers.map(({ provider: n, operational, detail }) => (
              <section className="card" key={n}>
                <h3>
                  {n} · {operational ? 'Operational' : detail}
                </h3>
                {n !== 'mock' && (
                  <div className="v-fields">
                    <label>
                      <input
                        type="checkbox"
                        checked={s.enabled.includes(n)}
                        onChange={() => set({ ...s, enabled: toggle(s.enabled, n) })}
                      />{' '}
                      Enabled
                    </label>
                    <label>
                      Model ID
                      <input
                        value={s.models[n]}
                        onChange={(e) => {
                          const rates = { ...s.rates }
                          delete rates[n]
                          set({ ...s, rates, models: { ...s.models, [n]: e.target.value } })
                        }}
                      />
                    </label>
                    <label>
                      USD / million
                      <input
                        type="number"
                        min={0}
                        value={s.rates[n] ?? ''}
                        onChange={(e) => set({ ...s, rates: { ...s.rates, [n]: Number(e.target.value) } })}
                      />
                    </label>
                  </div>
                )}
                <button disabled={busy} onClick={() => void apply(n)}>
                  Test {n} connection
                </button>
              </section>
            ))}
            <button className="primary" disabled={busy} onClick={() => void apply()}>
              Save settings
            </button>
            <span role="status">{message}</span>
            <h2>
              Usage · {requests} external attempts · USD {reserved.toFixed(6)} counted
            </h2>
            {usage.map((u, i) => (
              <p key={i}>
                {u.created_at} · {u.provider} {u.model} · {u.task} · {u.status} · {u.total_tokens ?? 'Unknown'}{' '}
                tokens · {u.estimated_cost == null ? 'Cost unknown' : 'Estimated USD ' + u.estimated_cost} ·{' '}
                {u.latency_ms} ms · retry {u.retry} {u.fallback ? '· fallback' : ''}
              </p>
            ))}
          </>
        )}
      </section>
    </div>
  )
}
