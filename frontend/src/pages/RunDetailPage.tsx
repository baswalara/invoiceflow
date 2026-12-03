import { useCallback, useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { ChevronDown, ChevronRight, Download, RotateCcw } from 'lucide-react'
import { API_BASE_URL, api, ApiError, formatMoney } from '../api/client'
import { EvidencePanel } from '../components/EvidencePanel'
import { HumanReviewPanel } from '../components/HumanReviewPanel'
import { RunTimeline } from '../components/RunTimeline'
import { StatusBadge } from '../components/StatusBadge'
import type { ExtractedField, RunDetail } from '../types/api'

function displayDecisionLabel(rec: string | null): string {
  if (rec === 'APPROVE') return 'APPROVED'
  if (rec === 'REVIEW') return 'REVIEW REQUIRED'
  if (rec === 'REJECT') return 'REJECTED'
  return rec ?? 'PENDING'
}

export function RunDetailPage() {
  const { runId } = useParams<{ runId: string }>()
  const [run, setRun] = useState<RunDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [retrying, setRetrying] = useState(false)
  const [expandedChecks, setExpandedChecks] = useState<Record<string, boolean>>({})

  const fetchRun = useCallback(async () => {
    if (!runId) return
    try {
      const res = await api.getRun(runId)
      setRun(res)
      setError(null)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to load run details.')
    } finally {
      setLoading(false)
    }
  }, [runId])

  useEffect(() => {
    fetchRun()
  }, [fetchRun])

  useEffect(() => {
    if (!run) return
    if (run.processing_status === 'QUEUED' || run.processing_status === 'RUNNING') {
      const timer = window.setTimeout(fetchRun, 1200)
      return () => window.clearTimeout(timer)
    }
  }, [run, fetchRun])

  async function handleRetry() {
    if (!runId || retrying) return
    setRetrying(true)
    try {
      await api.retryRun(runId)
      await fetchRun()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to retry run.')
    } finally {
      setRetrying(false)
    }
  }

  if (loading) {
    return <div className="if-card h-48 animate-pulse" />
  }

  if (error || !run) {
    return (
      <div
        role="alert"
        className="rounded-xl border border-[var(--if-danger-border)] bg-[var(--if-danger-bg)] p-4 text-sm text-[var(--if-danger-text)]"
      >
        {error ?? 'Run not found.'}
      </div>
    )
  }

  const ext = run.extracted_data ?? {}
  const invNo = (ext.invoice_number as ExtractedField | undefined)?.value ?? '—'
  const invDate =
    (ext.normalized_invoice_date as string | undefined) ??
    (ext.invoice_date as ExtractedField | undefined)?.value ??
    '—'
  const invCur =
    (ext.normalized_currency as string | undefined) ??
    (ext.currency as ExtractedField | undefined)?.value
  const invTotal =
    (ext.normalized_total_amount as string | undefined) ??
    (ext.total_amount as ExtractedField | undefined)?.value

  const poTotalNum = Number(run.po_comparison?.po_total ?? 0)
  const prevNum = Number(run.po_comparison?.previously_counted ?? 0)
  const curNum = Number(run.po_comparison?.invoice_total ?? 0)
  const prevPct = poTotalNum > 0 ? Math.min(100, (prevNum / poTotalNum) * 100) : 0
  const curPct = poTotalNum > 0 ? Math.min(100 - prevPct, (curNum / poTotalNum) * 100) : 0
  const overBalance = Number(run.po_comparison?.remaining_after ?? 0) < 0

  const bannerAccent =
    run.recommendation === 'APPROVE'
      ? 'border-l-4 border-l-[#16A36A]'
      : run.recommendation === 'REVIEW'
        ? 'border-l-4 border-l-[#D99A27]'
        : run.recommendation === 'REJECT'
          ? 'border-l-4 border-l-[#DC5555]'
          : ''

  return (
    <div className="space-y-6">
      {/* A. Decision Summary Header */}
      <div className={`if-card p-5 ${bannerAccent}`}>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              {run.recommendation && (
                <StatusBadge value={run.recommendation} label={displayDecisionLabel(run.recommendation)} />
              )}
              <StatusBadge value={run.processing_status} />
              {run.extraction_method && (
                <span className="rounded-full border border-[var(--if-border)] bg-[var(--if-bg-primary)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--if-text-secondary)]">
                  {run.extraction_method}
                </span>
              )}
              {run.processing_duration_ms !== null && (
                <span className="if-tabular text-xs text-[var(--if-text-secondary)]">
                  {run.processing_duration_ms} ms
                </span>
              )}
            </div>
            <h2 className="if-display text-base font-semibold leading-snug text-[var(--if-text-primary)]">
              {run.recommendation_summary ?? `Processing ${run.original_filename}...`}
            </h2>
            {run.error_message && (
              <p role="alert" className="text-xs font-medium text-[var(--if-danger-text)]">
                {run.error_message}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {(run.processing_status === 'FAILED' || run.processing_status === 'INTERRUPTED') && (
              <button
                type="button"
                disabled={retrying}
                onClick={handleRetry}
                className="if-pressable inline-flex items-center gap-1.5 rounded-lg bg-[var(--if-accent)] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[var(--if-accent-hover)] disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{retrying ? 'Retrying...' : 'Retry Run'}</span>
              </button>
            )}
            {run.document_download_url && (
              <a
                href={`${API_BASE_URL}${run.document_download_url}`}
                target="_blank"
                rel="noreferrer"
                className="if-pressable inline-flex items-center gap-1.5 rounded-lg border border-[var(--if-border-strong)] bg-white px-3.5 py-2 text-xs font-semibold text-[var(--if-text-primary)] hover:bg-[var(--if-bg-primary)]"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Original PDF</span>
              </a>
            )}
          </div>
        </div>

        <dl className="mt-5 grid grid-cols-2 gap-4 border-t border-[var(--if-border)] pt-4 sm:grid-cols-5">
          <div>
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Vendor</dt>
            <dd className="mt-0.5 text-sm font-semibold">{run.matched_vendor?.legal_name ?? 'Unresolved'}</dd>
          </div>
          <div>
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Invoice #</dt>
            <dd className="if-tabular mt-0.5 text-sm font-semibold">{invNo}</dd>
          </div>
          <div>
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Invoice Date</dt>
            <dd className="if-tabular mt-0.5 text-sm font-medium">{invDate}</dd>
          </div>
          <div>
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Invoice Amount</dt>
            <dd className="if-tabular if-display mt-0.5 text-base font-semibold text-[var(--if-accent-text)]">
              {formatMoney(invTotal, invCur)}
            </dd>
          </div>
          <div>
            <dt className="if-eyebrow text-[10px] text-[var(--if-text-secondary)]">Matched PO</dt>
            <dd className="if-tabular mt-0.5 text-sm font-semibold">{run.matched_po?.po_number ?? 'None'}</dd>
          </div>
        </dl>
      </div>

      {/* B. PO Reconciliation */}
      {run.po_comparison && (
        <div className="if-card p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-[var(--if-text-primary)]">
                PO Reconciliation ({run.po_comparison.po_number})
              </h2>
              <p className="text-xs text-[var(--if-text-secondary)]">
                Cumulative balance utilization across prior approved/accepted runs
              </p>
            </div>
            <div className="flex items-center gap-3 text-[11px] text-[var(--if-text-secondary)]">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-slate-400" /> Previously invoiced
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className={`h-2 w-2 rounded-full ${overBalance ? 'bg-[#D99A27]' : 'bg-[#13B8A6]'}`} /> Current invoice
              </span>
            </div>
          </div>

          <div className="mt-4 h-3 w-full overflow-hidden rounded-full bg-[var(--if-bg-secondary)]">
            <div className="flex h-full w-full">
              {prevPct > 0 && <div style={{ width: `${prevPct}%` }} className="bg-slate-400" />}
              {curPct > 0 && (
                <div
                  style={{ width: `${curPct}%` }}
                  className={overBalance ? 'bg-[#D99A27]' : 'bg-[#13B8A6]'}
                />
              )}
            </div>
          </div>

          <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            <div>
              <dt className="text-xs text-[var(--if-text-secondary)]">PO Total</dt>
              <dd className="if-tabular mt-0.5 text-sm font-semibold">
                {formatMoney(run.po_comparison.po_total, run.po_comparison.currency)}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-[var(--if-text-secondary)]">Previously Invoiced</dt>
              <dd className="if-tabular mt-0.5 text-sm font-medium">
                {formatMoney(run.po_comparison.previously_counted, run.po_comparison.currency)}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-[var(--if-text-secondary)]">Remaining Before</dt>
              <dd className="if-tabular mt-0.5 text-sm font-medium">
                {formatMoney(run.po_comparison.remaining_before, run.po_comparison.currency)}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-[var(--if-text-secondary)]">Current Invoice</dt>
              <dd className="if-tabular mt-0.5 text-sm font-semibold text-[var(--if-accent-text)]">
                {formatMoney(run.po_comparison.invoice_total, run.po_comparison.currency)}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-[var(--if-text-secondary)]">Tolerance</dt>
              <dd className="if-tabular mt-0.5 text-sm font-medium">
                {formatMoney(run.po_comparison.tolerance, run.po_comparison.currency)}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-[var(--if-text-secondary)]">Remaining After</dt>
              <dd className={`if-tabular mt-0.5 text-sm font-semibold ${overBalance ? 'text-[var(--if-warning-text)]' : ''}`}>
                {formatMoney(run.po_comparison.remaining_after, run.po_comparison.currency)}
              </dd>
            </div>
          </dl>
        </div>
      )}

      {/* C. Policy & Validation Cards */}
      {run.decision_checks.length > 0 && (
        <div className="if-card p-5">
          <h2 className="text-sm font-semibold text-[var(--if-text-primary)]">
            Policy &amp; Validation Checks
          </h2>
          <p className="text-xs text-[var(--if-text-secondary)]">
            Deterministic financial rules evaluated against extracted invoice and procurement data
          </p>
          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
            {run.decision_checks.map((chk, idx) => {
              const key = `${chk.code}-${idx}`
              const hasEv = chk.evidence && Object.keys(chk.evidence).length > 0
              const isOpen = !!expandedChecks[key]
              const badgeVal = chk.status === 'WARNING' ? 'REVIEW' : chk.status
              return (
                <div
                  key={key}
                  className="rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)]/50 p-3.5"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="text-xs font-semibold text-[var(--if-text-primary)]">
                      {chk.label}
                    </div>
                    <StatusBadge value={badgeVal} />
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-[var(--if-text-secondary)]">
                    {chk.message}
                  </p>
                  {hasEv && (
                    <div className="mt-2">
                      <button
                        type="button"
                        onClick={() =>
                          setExpandedChecks((prev) => ({ ...prev, [key]: !prev[key] }))
                        }
                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--if-accent-text)] hover:underline"
                      >
                        {isOpen ? (
                          <ChevronDown className="h-3 w-3" aria-hidden="true" />
                        ) : (
                          <ChevronRight className="h-3 w-3" aria-hidden="true" />
                        )}
                        <span>{isOpen ? 'Hide evidence' : 'View evidence'}</span>
                      </button>
                      {isOpen && (
                        <pre className="if-tabular mt-1.5 overflow-x-auto rounded-md border border-[var(--if-border)] bg-white p-2 text-[11px] text-[var(--if-text-secondary)]">
                          {JSON.stringify(chk.evidence, null, 2)}
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* E. Human Review */}
      {run.processing_status === 'COMPLETED' && (
        <HumanReviewPanel
          runId={run.id}
          recommendation={run.recommendation}
          recommendationSummary={run.recommendation_summary}
          humanDisposition={run.human_disposition}
          humanReviewNote={run.human_review_note}
          humanReviewedBy={run.human_reviewed_by}
          humanReviewedAt={run.human_reviewed_at}
          onUpdated={fetchRun}
        />
      )}

      {/* D. Extracted Invoice Data */}
      <EvidencePanel extractedData={run.extracted_data} extractionMethod={run.extraction_method} />

      {/* Live Timeline */}
      <RunTimeline events={run.events} />
    </div>
  )
}
