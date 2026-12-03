import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  Banknote,
  Building2,
  CheckCircle2,
  ChevronRight,
  Clock,
  FileText,
  FileUp,
  ShoppingBag,
  XCircle,
} from 'lucide-react'
import { api, ApiError, formatMoney } from '../api/client'
import { EmptyState } from '../components/EmptyState'
import { MetricCard } from '../components/MetricCard'
import { StatusBadge } from '../components/StatusBadge'
import type { DashboardSummary, RunListItem } from '../types/api'

export function OverviewPage() {
  const [data, setData] = useState<DashboardSummary | null>(null)
  const [runsForChart, setRunsForChart] = useState<RunListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    Promise.all([api.dashboardSummary(), api.listRuns({ page: 1, page_size: 100, sort: 'oldest' })])
      .then(([summary, list]) => {
        if (active) {
          setData(summary)
          setRunsForChart(list.items)
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof ApiError ? err.message : 'Failed to load dashboard.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const dailyBuckets = useMemo(() => {
    const map = new Map<string, { label: string; count: number; approve: number; review: number; reject: number }>()
    for (const r of runsForChart) {
      const day = new Date(r.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
      const entry = map.get(day) ?? { label: day, count: 0, approve: 0, review: 0, reject: 0 }
      entry.count += 1
      if (r.recommendation === 'APPROVE') entry.approve += 1
      else if (r.recommendation === 'REVIEW') entry.review += 1
      else if (r.recommendation === 'REJECT') entry.reject += 1
      map.set(day, entry)
    }
    return Array.from(map.values()).slice(-7)
  }, [runsForChart])

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="if-card h-28 animate-pulse" />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="if-card h-64 animate-pulse lg:col-span-2" />
          <div className="if-card h-64 animate-pulse" />
        </div>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div
        role="alert"
        className="rounded-xl border border-[var(--if-danger-border)] bg-[var(--if-danger-bg)] p-4 text-sm text-[var(--if-danger-text)]"
      >
        {error ?? 'Dashboard unavailable.'}
      </div>
    )
  }

  const approveCount = data.recommendations.APPROVE ?? 0
  const reviewCount = data.recommendations.REVIEW ?? 0
  const rejectCount = data.recommendations.REJECT ?? 0
  const decidedTotal = approveCount + reviewCount + rejectCount

  const currencyEntries = Object.entries(data.totals_by_currency)
  const primaryValueDisplay =
    currencyEntries.length > 0
      ? currencyEntries.map(([c, v]) => formatMoney(v, c)).join(' · ')
      : 'INR 0.00'

  const todayLabel = new Date().toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })

  const maxBucket = Math.max(1, ...dailyBuckets.map((b) => b.count))

  return (
    <div className="space-y-6">
      {/* Greeting & Date Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="if-display text-xl font-semibold text-[var(--if-text-primary)]">
            Financial Operations Overview
          </h2>
          <p className="mt-0.5 text-xs text-[var(--if-text-secondary)]">
            {todayLabel} · Real-time metrics from persisted PostgreSQL runs
          </p>
        </div>
        <Link
          to="/process"
          className="if-pressable inline-flex items-center gap-2 rounded-lg bg-[var(--if-accent)] px-4 py-2 text-xs font-semibold text-white shadow-xs hover:bg-[var(--if-accent-hover)]"
        >
          <FileUp className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Process Invoice</span>
        </Link>
      </div>

      {/* 5 KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <MetricCard
          label="Total Processed"
          value={data.total_runs}
          description={`${data.completed_runs} completed · ${data.failed_runs} failed`}
          icon={FileText}
          tone="teal"
        />
        <MetricCard
          label="Approved Invoices"
          value={approveCount}
          description={decidedTotal ? `${Math.round((approveCount / decidedTotal) * 100)}% of decided runs` : 'No decided runs'}
          icon={CheckCircle2}
          tone="success"
        />
        <MetricCard
          label="Pending Reviews"
          value={reviewCount}
          description="Exceptions & ambiguities"
          icon={AlertTriangle}
          tone="warning"
        />
        <MetricCard
          label="Rejected Invoices"
          value={rejectCount}
          description="Duplicates & blocked vendors"
          icon={XCircle}
          tone="danger"
        />
        <MetricCard
          label="Total Invoice Value"
          value={primaryValueDisplay}
          description="Across completed runs"
          icon={Banknote}
          tone="neutral"
        />
      </div>

      {/* Two-Column Analytics + Activity */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* LEFT: Activity Chart & Decision Distribution */}
        <div className="if-card flex flex-col justify-between p-5 lg:col-span-2">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-sm font-semibold text-[var(--if-text-primary)]">
                  Processing Volume &amp; Decision Distribution
                </h3>
                <p className="text-xs text-[var(--if-text-secondary)]">
                  Actual run counts grouped by date and outcome
                </p>
              </div>
              <div className="flex items-center gap-3 text-[11px] font-medium text-[var(--if-text-secondary)]">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-[#16A36A]" /> Approve
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-[#D99A27]" /> Review
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-[#DC5555]" /> Reject
                </span>
              </div>
            </div>

            {dailyBuckets.length === 0 ? (
              <div className="mt-6 rounded-xl border border-dashed border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 py-10 text-center text-xs text-[var(--if-text-secondary)]">
                Process your first invoice to populate activity volume.
              </div>
            ) : (
              <div className="mt-6 flex h-36 items-end gap-3 border-b border-[var(--if-border)] pb-3">
                {dailyBuckets.map((b) => {
                  const totalPct = Math.max(12, Math.round((b.count / maxBucket) * 100))
                  return (
                    <div key={b.label} className="flex flex-1 flex-col items-center gap-2">
                      <span className="if-tabular text-[11px] font-semibold text-[var(--if-text-primary)]">
                        {b.count}
                      </span>
                      <div
                        style={{ height: `${totalPct}%` }}
                        className="flex w-full max-w-[40px] flex-col-reverse overflow-hidden rounded-t-md bg-[var(--if-bg-secondary)]"
                      >
                        {b.approve > 0 && (
                          <div
                            style={{ height: `${(b.approve / b.count) * 100}%` }}
                            className="w-full bg-[#16A36A]"
                          />
                        )}
                        {b.review > 0 && (
                          <div
                            style={{ height: `${(b.review / b.count) * 100}%` }}
                            className="w-full bg-[#D99A27]"
                          />
                        )}
                        {b.reject > 0 && (
                          <div
                            style={{ height: `${(b.reject / b.count) * 100}%` }}
                            className="w-full bg-[#DC5555]"
                          />
                        )}
                      </div>
                      <span className="if-tabular text-[10.5px] text-[var(--if-text-secondary)]">
                        {b.label}
                      </span>
                    </div>
                  )
                })}
              </div>
            )}
          </div>

          {/* Approval vs Review Bar */}
          <div className="mt-5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-medium text-[var(--if-text-secondary)]">Outcome Split</span>
              <span className="if-tabular font-medium text-[var(--if-text-primary)]">
                {decidedTotal} total decided
              </span>
            </div>
            <div className="mt-2 flex h-2.5 w-full overflow-hidden rounded-full bg-[var(--if-bg-secondary)]">
              {decidedTotal > 0 && (
                <>
                  <div style={{ width: `${(approveCount / decidedTotal) * 100}%` }} className="bg-[#16A36A]" />
                  <div style={{ width: `${(reviewCount / decidedTotal) * 100}%` }} className="bg-[#D99A27]" />
                  <div style={{ width: `${(rejectCount / decidedTotal) * 100}%` }} className="bg-[#DC5555]" />
                </>
              )}
            </div>
          </div>
        </div>

        {/* RIGHT: Recent Activity & Quick Actions */}
        <div className="if-card flex flex-col justify-between p-5">
          <div>
            <h3 className="text-sm font-semibold text-[var(--if-text-primary)]">Recent Activity</h3>
            <p className="text-xs text-[var(--if-text-secondary)]">Latest runs &amp; quick shortcuts</p>

            {data.recent_runs.length === 0 ? (
              <p className="mt-6 text-xs text-[var(--if-text-secondary)]">No recent runs yet.</p>
            ) : (
              <ul className="mt-4 divide-y divide-[var(--if-border)]">
                {data.recent_runs.slice(0, 4).map((r) => (
                  <li key={r.id} className="py-2.5 first:pt-0 last:pb-0">
                    <Link
                      to={`/runs/${r.id}`}
                      className="group flex items-center justify-between gap-2 rounded-lg py-0.5 hover:text-[var(--if-accent-text)]"
                    >
                      <div className="min-w-0">
                        <div className="truncate text-xs font-semibold text-[var(--if-text-primary)] group-hover:text-[var(--if-accent-text)]">
                          {r.invoice_number ?? r.original_filename}
                        </div>
                        <div className="if-tabular flex items-center gap-1.5 text-[11px] text-[var(--if-text-secondary)]">
                          <Clock className="h-3 w-3" aria-hidden="true" />
                          <span>{new Date(r.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                          <span>·</span>
                          <span>{formatMoney(r.total_amount, r.currency)}</span>
                        </div>
                      </div>
                      {r.recommendation ? (
                        <StatusBadge value={r.recommendation} />
                      ) : (
                        <StatusBadge value={r.processing_status} />
                      )}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="mt-5 space-y-2 border-t border-[var(--if-border)] pt-4">
            <div className="if-eyebrow text-[10px] text-[var(--if-text-muted)]">Quick Actions</div>
            <div className="grid grid-cols-2 gap-2">
              <Link
                to="/purchase-orders"
                className="if-pressable flex items-center gap-2 rounded-lg border border-[var(--if-border)] bg-[var(--if-bg-primary)] px-3 py-2 text-xs font-medium text-[var(--if-text-primary)] hover:border-[var(--if-accent)]"
              >
                <ShoppingBag className="h-3.5 w-3.5 text-[var(--if-accent)]" aria-hidden="true" />
                <span>View POs</span>
              </Link>
              <Link
                to="/vendors"
                className="if-pressable flex items-center gap-2 rounded-lg border border-[var(--if-border)] bg-[var(--if-bg-primary)] px-3 py-2 text-xs font-medium text-[var(--if-text-primary)] hover:border-[var(--if-accent)]"
              >
                <Building2 className="h-3.5 w-3.5 text-[var(--if-accent)]" aria-hidden="true" />
                <span>Vendors</span>
              </Link>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Recent Invoices Table */}
      <div className="if-card overflow-hidden">
        <div className="flex items-center justify-between border-b border-[var(--if-border)] px-5 py-4">
          <div>
            <h3 className="text-sm font-semibold text-[var(--if-text-primary)]">Recent Invoices</h3>
            <p className="text-xs text-[var(--if-text-secondary)]">Click any row to inspect extraction evidence and checks</p>
          </div>
          <Link
            to="/history"
            className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--if-accent-text)] hover:underline"
          >
            <span>View all</span>
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>

        {data.recent_runs.length === 0 ? (
          <EmptyState
            icon={FileUp}
            title="No invoices processed yet"
            description="Upload a PDF invoice to see live stage execution, vendor matching, PO balance checks, and an explainable recommendation."
            action={
              <Link
                to="/process"
                className="if-pressable inline-flex items-center gap-2 rounded-lg bg-[var(--if-accent)] px-4 py-2 text-xs font-semibold text-white hover:bg-[var(--if-accent-hover)]"
              >
                <FileUp className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Upload first invoice</span>
              </Link>
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 text-[11px] font-semibold uppercase tracking-wider text-[var(--if-text-secondary)]">
                  <th className="px-5 py-3">Invoice #</th>
                  <th className="px-4 py-3">Vendor</th>
                  <th className="px-4 py-3 text-right">Amount</th>
                  <th className="px-4 py-3">Matched PO</th>
                  <th className="px-4 py-3">Processing Date</th>
                  <th className="px-4 py-3">Decision Status</th>
                  <th className="px-5 py-3 text-right">
                    <span className="sr-only">Inspect</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--if-border)]">
                {data.recent_runs.map((r) => (
                  <tr key={r.id} className="transition-colors hover:bg-[var(--if-bg-primary)]">
                    <td className="px-5 py-3">
                      <div className="font-semibold text-[var(--if-text-primary)]">
                        {r.invoice_number ?? 'Pending'}
                      </div>
                      <div className="text-xs text-[var(--if-text-secondary)]">{r.original_filename}</div>
                    </td>
                    <td className="px-4 py-3 text-[var(--if-text-primary)]">{r.vendor_name ?? '—'}</td>
                    <td className="if-tabular px-4 py-3 text-right font-semibold">
                      {formatMoney(r.total_amount, r.currency)}
                    </td>
                    <td className="if-tabular px-4 py-3 text-[var(--if-text-secondary)]">
                      {r.matched_po_number ?? '—'}
                    </td>
                    <td className="if-tabular px-4 py-3 text-xs text-[var(--if-text-secondary)]">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">
                      {r.recommendation ? (
                        <StatusBadge value={r.recommendation} />
                      ) : (
                        <StatusBadge value={r.processing_status} />
                      )}
                    </td>
                    <td className="px-5 py-3 text-right">
                      <Link
                        to={`/runs/${r.id}`}
                        className="inline-flex items-center gap-0.5 text-xs font-semibold text-[var(--if-accent-text)] hover:underline"
                      >
                        <span>Inspect</span>
                        <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
