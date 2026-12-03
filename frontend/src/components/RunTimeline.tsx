import { useState } from 'react'
import { motion } from 'motion/react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import type { RunEvent } from '../types/api'
import { StatusBadge } from './StatusBadge'

const PIPELINE_STAGES: Array<{
  title: string
  codes: string[]
}> = [
  { title: '1. PDF Received', codes: ['FILE_RECEIVED'] },
  { title: '2. Document Classification', codes: ['DOC_VALIDATION'] },
  { title: '3. Text Extraction / OCR', codes: ['TEXT_EXTRACTION', 'OCR_FALLBACK'] },
  { title: '4. Field Validation', codes: ['FIELD_EXTRACTION', 'FIELD_VALIDATION'] },
  { title: '5. Vendor Identification', codes: ['VENDOR_MATCHING'] },
  { title: '6. Purchase Order Matching', codes: ['PO_MATCHING'] },
  { title: '7. Duplicate Detection', codes: ['DUPLICATE_DETECTION'] },
  { title: '8. Financial Reconciliation', codes: ['RECONCILIATION'] },
  { title: '9. Decision Generation', codes: ['DECISION'] },
]

export function RunTimeline({ events }: { events: RunEvent[] }) {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})

  const eventByCode = new Map<string, RunEvent>()
  for (const ev of events) {
    eventByCode.set(ev.stage_code, ev)
  }

  const extraEvents = events.filter(
    (ev) => !PIPELINE_STAGES.some((s) => s.codes.includes(ev.stage_code)),
  )

  return (
    <div className="if-card p-5">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-[var(--if-text-primary)]">
            Live Processing Timeline
          </h2>
          <p className="text-xs text-[var(--if-text-secondary)]">
            Persisted stage-by-stage execution from the backend pipeline
          </p>
        </div>
        <span className="if-tabular text-xs font-medium text-[var(--if-text-secondary)]">
          {events.length} events recorded
        </span>
      </div>

      <ol className="mt-4 space-y-2.5">
        {PIPELINE_STAGES.map((stage) => {
          const matched = stage.codes
            .map((c) => eventByCode.get(c))
            .filter((x): x is RunEvent => Boolean(x))
          const primary = matched[matched.length - 1]
          const status = primary?.status ?? 'WAITING'
          const message =
            matched.map((m) => m.message).join(' · ') || 'Waiting for preceding stage...'
          const mergedDetails = matched.reduce<Record<string, unknown>>((acc, m) => {
            if (m.details && Object.keys(m.details).length > 0) {
              acc[m.stage_code] = m.details
            }
            return acc
          }, {})
          const hasDetails = Object.keys(mergedDetails).length > 0
          const isOpen = !!expanded[stage.title]

          return (
            <motion.li
              key={stage.title}
              layout
              initial={{ opacity: 0.7 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.15 }}
              className="rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 p-3.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <StatusBadge value={status} />
                  <span className="text-xs font-semibold text-[var(--if-text-primary)]">
                    {stage.title}
                  </span>
                </div>
                {primary && (
                  <span className="if-tabular text-[11px] text-[var(--if-text-secondary)]">
                    {new Date(primary.created_at).toLocaleTimeString()}
                  </span>
                )}
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-[var(--if-text-secondary)]">
                {message}
              </p>
              {hasDetails && (
                <div className="mt-2">
                  <button
                    type="button"
                    onClick={() =>
                      setExpanded((prev) => ({ ...prev, [stage.title]: !prev[stage.title] }))
                    }
                    className="inline-flex items-center gap-1 text-[11px] font-semibold text-[var(--if-accent-text)] hover:underline"
                  >
                    {isOpen ? (
                      <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                    ) : (
                      <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                    )}
                    <span>{isOpen ? 'Hide details' : 'Inspect details'}</span>
                  </button>
                  {isOpen && (
                    <pre className="if-tabular mt-2 overflow-x-auto rounded-lg border border-[var(--if-border)] bg-white p-2.5 text-[11px] text-[var(--if-text-secondary)]">
                      {JSON.stringify(mergedDetails, null, 2)}
                    </pre>
                  )}
                </div>
              )}
            </motion.li>
          )
        })}

        {extraEvents.map((ev) => (
          <li
            key={ev.id}
            className="rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 p-3.5"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <StatusBadge value={ev.status} />
                <span className="text-xs font-semibold text-[var(--if-text-primary)]">
                  {ev.stage_name}
                </span>
              </div>
              <span className="if-tabular text-[11px] text-[var(--if-text-secondary)]">
                {new Date(ev.created_at).toLocaleTimeString()}
              </span>
            </div>
            <p className="mt-1.5 text-xs text-[var(--if-text-secondary)]">{ev.message}</p>
          </li>
        ))}
      </ol>
    </div>
  )
}
