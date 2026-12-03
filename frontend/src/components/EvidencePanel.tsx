import { useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import type { ExtractedField } from '../types/api'

const FIELD_LABELS: Array<[string, string]> = [
  ['vendor_name', 'Vendor Name'],
  ['vendor_tax_id', 'Vendor Tax ID / GSTIN'],
  ['invoice_number', 'Invoice Number'],
  ['invoice_date', 'Invoice Date'],
  ['due_date', 'Due Date'],
  ['po_reference', 'PO Reference'],
  ['currency', 'Currency'],
  ['subtotal', 'Subtotal'],
  ['tax_amount', 'Tax Amount'],
  ['total_amount', 'Grand Total'],
]

interface LineItem {
  description: string
  quantity: string | null
  unit_price: string | null
  line_total: string | null
  source_page: number
  confidence: number
}

export function EvidencePanel({
  extractedData,
  extractionMethod,
}: {
  extractedData: Record<string, unknown> | null
  extractionMethod: string | null
}) {
  const [showEvidence, setShowEvidence] = useState(true)

  if (!extractedData) return null

  const lineItems = (Array.isArray(extractedData.line_items)
    ? extractedData.line_items
    : []) as LineItem[]

  return (
    <div className="if-card p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-[var(--if-text-primary)]">
            Extracted Invoice Data &amp; Evidence
          </h2>
          <p className="text-xs text-[var(--if-text-secondary)]">
            Extraction path: <span className="font-semibold text-[var(--if-text-primary)]">{extractionMethod ?? '—'}</span>
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowEvidence((v) => !v)}
          className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--if-accent-text)] hover:underline"
        >
          {showEvidence ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
          <span>{showEvidence ? 'Collapse' : 'Expand'}</span>
        </button>
      </div>

      {showEvidence && (
        <div className="mt-4 space-y-5">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 text-[11px] font-semibold uppercase tracking-wider text-[var(--if-text-secondary)]">
                  <th className="px-3 py-2.5">Field</th>
                  <th className="px-3 py-2.5">Extracted Value</th>
                  <th className="px-3 py-2.5">Source</th>
                  <th className="px-3 py-2.5">Confidence</th>
                  <th className="px-3 py-2.5">Evidence Snippet</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--if-border)]">
                {FIELD_LABELS.map(([key, label]) => {
                  const field = extractedData[key] as ExtractedField | undefined
                  const val = field?.value
                  const conf = field?.confidence ?? 0
                  return (
                    <tr key={key} className="align-top">
                      <td className="px-3 py-2.5 text-xs font-medium text-[var(--if-text-primary)]">
                        {label}
                      </td>
                      <td className="if-tabular px-3 py-2.5 text-xs">
                        {val ? (
                          <span className="font-semibold text-[var(--if-text-primary)]">{val}</span>
                        ) : (
                          <span className="rounded bg-[var(--if-warning-bg)] px-1.5 py-0.5 text-[11px] font-medium text-[var(--if-warning-text)]">
                            Not found
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-xs text-[var(--if-text-secondary)]">
                        {field?.source ?? 'not_found'}
                        {field?.page ? ` (p.${field.page})` : ''}
                      </td>
                      <td className="if-tabular px-3 py-2.5 text-xs font-medium text-[var(--if-text-secondary)]">
                        {Math.round(conf * 100)}%
                      </td>
                      <td className="px-3 py-2.5 text-xs text-[var(--if-text-secondary)]">
                        {field?.evidence ?? '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {lineItems.length > 0 && (
            <div>
              <div className="if-eyebrow mb-2 text-[10.5px] text-[var(--if-text-secondary)]">
                Extracted Line Items ({lineItems.length})
              </div>
              <div className="overflow-x-auto rounded-lg border border-[var(--if-border)]">
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 text-[10.5px] font-semibold uppercase tracking-wider text-[var(--if-text-secondary)]">
                      <th className="px-3 py-2">Description</th>
                      <th className="px-3 py-2 text-right">Qty</th>
                      <th className="px-3 py-2 text-right">Unit Price</th>
                      <th className="px-3 py-2 text-right">Line Total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--if-border)]">
                    {lineItems.map((li, i) => (
                      <tr key={i}>
                        <td className="px-3 py-2 font-medium text-[var(--if-text-primary)]">{li.description}</td>
                        <td className="if-tabular px-3 py-2 text-right">{li.quantity ?? '—'}</td>
                        <td className="if-tabular px-3 py-2 text-right">{li.unit_price ?? '—'}</td>
                        <td className="if-tabular px-3 py-2 text-right font-semibold">{li.line_total ?? '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
