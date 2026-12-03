import { ShieldCheck } from 'lucide-react'

export function SettingsPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="if-card p-6">
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="h-5 w-5 text-[var(--if-accent)]" aria-hidden="true" />
          <h2 className="if-display text-base font-semibold text-[var(--if-text-primary)]">
            Workspace &amp; Policy Configuration
          </h2>
        </div>
        <p className="mt-1 text-xs text-[var(--if-text-secondary)]">
          Read-only view of the active deterministic AP decision policy and runtime limits.
        </p>

        <dl className="mt-5 grid grid-cols-1 gap-4 border-t border-[var(--if-border)] pt-4 sm:grid-cols-2">
          <div className="rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 p-4">
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Active Reviewer</dt>
            <dd className="mt-1 text-sm font-semibold">demo_reviewer (Cookie Session)</dd>
          </div>
          <div className="rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 p-4">
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Upload Limits</dt>
            <dd className="if-tabular mt-1 text-sm font-semibold">10 MB max · 10 pages max · PDF only</dd>
          </div>
          <div className="rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 p-4">
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Confidence Threshold</dt>
            <dd className="if-tabular mt-1 text-sm font-semibold">≥ 90% required for auto-approval</dd>
          </div>
          <div className="rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 p-4">
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Financial Precision</dt>
            <dd className="mt-1 text-sm font-semibold">Python Decimal + PostgreSQL NUMERIC(14,2)</dd>
          </div>
        </dl>
      </div>
    </div>
  )
}
