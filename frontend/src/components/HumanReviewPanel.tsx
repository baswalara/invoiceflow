import { useState } from 'react'
import { api, ApiError } from '../api/client'
import type { HumanDisposition, Recommendation } from '../types/api'
import { StatusBadge } from './StatusBadge'

export function HumanReviewPanel({
  runId,
  recommendation,
  recommendationSummary,
  humanDisposition,
  humanReviewNote,
  humanReviewedBy,
  humanReviewedAt,
  onUpdated,
}: {
  runId: string
  recommendation: Recommendation | null
  recommendationSummary: string | null
  humanDisposition: HumanDisposition
  humanReviewNote: string | null
  humanReviewedBy: string | null
  humanReviewedAt: string | null
  onUpdated: () => void
}) {
  const [note, setNote] = useState(humanReviewNote ?? '')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [successMsg, setSuccessMsg] = useState<string | null>(null)

  async function submitAction(action: 'ACCEPTED' | 'REJECTED' | 'OVERRIDDEN') {
    setError(null)
    setSuccessMsg(null)
    if ((action === 'REJECTED' || action === 'OVERRIDDEN') && !note.trim()) {
      setError('A reviewer note is required when rejecting or overriding a system recommendation.')
      return
    }
    setSubmitting(true)
    try {
      await api.reviewRun(runId, action, note.trim())
      setSuccessMsg(`Human disposition recorded as ${action}.`)
      onUpdated()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to save human review.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="if-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-[var(--if-text-primary)]">
            Human Review &amp; Disposition
          </h2>
          <p className="text-xs text-[var(--if-text-secondary)]">
            System recommendation ({recommendation ?? '—'}) remains immutable in the audit trail.
          </p>
        </div>
        <StatusBadge value={humanDisposition} />
      </div>

      {recommendation === 'REVIEW' && recommendationSummary && (
        <div className="mt-3 rounded-lg border border-[var(--if-warning-border)] bg-[var(--if-warning-bg)] px-3.5 py-2.5 text-xs text-[var(--if-warning-text)]">
          <span className="font-semibold">Reason for review: </span>
          {recommendationSummary}
        </div>
      )}

      {humanReviewedBy && (
        <div className="mt-3 rounded-lg border border-[var(--if-border)] bg-[var(--if-bg-primary)] px-3.5 py-2.5 text-xs text-[var(--if-text-secondary)]">
          Last reviewed by <span className="font-semibold text-[var(--if-text-primary)]">{humanReviewedBy}</span>
          {humanReviewedAt ? ` on ${new Date(humanReviewedAt).toLocaleString()}` : ''}
          {humanReviewNote ? ` — "${humanReviewNote}"` : ''}
        </div>
      )}

      <div className="mt-4">
        <label htmlFor="review-note" className="block text-xs font-medium text-[var(--if-text-secondary)]">
          Reviewer Note (required for Reject or Override)
        </label>
        <textarea
          id="review-note"
          rows={2}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Document the PO amendment, email confirmation, or rejection reason..."
          className="mt-1.5 w-full rounded-lg border border-[var(--if-border-strong)] bg-[var(--if-bg-primary)]/50 px-3 py-2 text-sm text-[var(--if-text-primary)] placeholder:text-[var(--if-text-muted)] focus:border-[var(--if-accent)] focus:bg-white"
        />
      </div>

      {error && (
        <p role="alert" className="mt-2 text-xs font-medium text-[var(--if-danger-text)]">
          {error}
        </p>
      )}
      {successMsg && (
        <p role="status" className="mt-2 text-xs font-medium text-[var(--if-success-text)]">
          {successMsg}
        </p>
      )}

      <div className="mt-4 flex flex-wrap gap-2.5">
        <button
          type="button"
          disabled={submitting}
          onClick={() => submitAction('ACCEPTED')}
          className="if-pressable rounded-lg bg-[var(--if-accent)] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[var(--if-accent-hover)] disabled:opacity-50"
        >
          Accept for Payment Queue
        </button>
        <button
          type="button"
          disabled={submitting}
          onClick={() => submitAction('OVERRIDDEN')}
          className="if-pressable rounded-lg border border-[var(--if-warning-border)] bg-[var(--if-warning-bg)] px-3.5 py-2 text-xs font-semibold text-[var(--if-warning-text)] hover:opacity-90 disabled:opacity-50"
        >
          Override Recommendation
        </button>
        <button
          type="button"
          disabled={submitting}
          onClick={() => submitAction('REJECTED')}
          className="if-pressable rounded-lg border border-[var(--if-danger-border)] bg-[var(--if-danger-bg)] px-3.5 py-2 text-xs font-semibold text-[var(--if-danger-text)] hover:opacity-90 disabled:opacity-50"
        >
          Reject Invoice
        </button>
      </div>
    </div>
  )
}
