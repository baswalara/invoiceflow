import { useState, type FormEvent } from 'react'
import { ArrowRight, Lock } from 'lucide-react'
import { api, ApiError } from '../api/client'
import { InvoiceFlowLogo } from '../components/AppSidebar'

export function LoginPage({ onSuccess }: { onSuccess: () => void }) {
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (!password.trim()) {
      setError('Please enter the demo password.')
      return
    }
    setLoading(true)
    try {
      await api.login(password)
      onSuccess()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to sign in.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col justify-center bg-[#101828] px-4 py-12">
      <div className="mx-auto w-full max-w-[410px]">
        <div className="mb-6 flex justify-center">
          <InvoiceFlowLogo />
        </div>

        <div className="rounded-2xl border border-[var(--if-border)] bg-white p-7 shadow-[var(--if-shadow-elevated)]">
          <h1 className="if-display text-xl font-semibold text-[var(--if-text-primary)]">
            Sign in to workspace
          </h1>
          <p className="mt-1 text-xs leading-relaxed text-[var(--if-text-secondary)]">
            Access Accounts Payable automation, live OCR extraction, and deterministic PO reconciliation.
          </p>

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            <div>
              <label htmlFor="demo-password" className="if-eyebrow block pb-1.5 text-[var(--if-text-secondary)]">
                Demo Password
              </label>
              <div className="relative">
                <Lock
                  className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--if-text-muted)]"
                  aria-hidden="true"
                />
                <input
                  id="demo-password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter demo password"
                  className="w-full rounded-lg border border-[var(--if-border-strong)] bg-[var(--if-bg-primary)] py-2 pl-9 pr-3 text-sm text-[var(--if-text-primary)] transition-colors focus:border-[var(--if-accent)] focus:bg-white"
                />
              </div>
            </div>

            {error && (
              <p
                role="alert"
                className="rounded-lg border border-[var(--if-danger-border)] bg-[var(--if-danger-bg)] px-3 py-2 text-xs font-medium text-[var(--if-danger-text)]"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="if-pressable flex w-full items-center justify-center gap-2 rounded-lg bg-[var(--if-accent)] px-4 py-2.5 text-sm font-semibold text-white shadow-xs hover:bg-[var(--if-accent-hover)] disabled:opacity-50"
            >
              <span>{loading ? 'Signing in...' : 'Sign in'}</span>
              {!loading && <ArrowRight className="h-4 w-4" aria-hidden="true" />}
            </button>
          </form>

          <div className="mt-5 rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)] p-3.5">
            <div className="flex items-center justify-between gap-2">
              <span className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">
                Temporary Password
              </span>
              <button
                type="button"
                onClick={() => setPassword('demo_login_admin')}
                className="text-[11px] font-semibold text-[var(--if-accent-text)] hover:underline"
              >
                Fill password
              </button>
            </div>
            <code className="if-tabular mt-1 block text-xs font-semibold text-[var(--if-text-primary)]">
              demo_login_admin
            </code>
            <p className="mt-2 text-[11px] leading-relaxed text-[var(--if-text-secondary)]">
              * This password is only for temporary purposes now. When the site will be deployed, this section will be removed and a new password would be generated and given to the user.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
