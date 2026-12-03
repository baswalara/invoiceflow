import { useEffect, useMemo, useState } from 'react'
import { Search, ShoppingBag } from 'lucide-react'
import { api, ApiError, formatMoney } from '../api/client'
import { EmptyState } from '../components/EmptyState'
import { StatusBadge } from '../components/StatusBadge'
import type { PurchaseOrderSummary } from '../types/api'

export function PurchaseOrdersPage() {
  const [pos, setPos] = useState<PurchaseOrderSummary[]>([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .listPurchaseOrders()
      .then(setPos)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Failed to load purchase orders.'))
      .finally(() => setLoading(false))
  }, [])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return pos.filter((po) => {
      if (statusFilter && po.status !== statusFilter) return false
      if (q) {
        const hay = `${po.po_number} ${po.vendor_name ?? ''} ${po.description}`.toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })
  }, [pos, search, statusFilter])

  if (loading) return <div className="if-card h-40 animate-pulse" />
  if (error) {
    return (
      <div role="alert" className="rounded-xl border border-[var(--if-danger-border)] bg-[var(--if-danger-bg)] p-4 text-sm text-[var(--if-danger-text)]">
        {error}
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="if-card flex flex-wrap items-center gap-3 p-4">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--if-text-muted)]" aria-hidden="true" />
          <input
            type="search"
            aria-label="Search purchase orders"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search PO number, vendor, or description..."
            className="w-full rounded-lg border border-[var(--if-border-strong)] bg-[var(--if-bg-primary)]/60 py-1.5 pl-9 pr-3 text-xs focus:border-[var(--if-accent)] focus:bg-white"
          />
        </div>
        <select
          aria-label="Filter PO status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-[var(--if-border-strong)] bg-white px-3 py-1.5 text-xs"
        >
          <option value="">All statuses</option>
          <option value="OPEN">OPEN</option>
          <option value="CLOSED">CLOSED</option>
          <option value="CANCELLED">CANCELLED</option>
        </select>
      </div>

      <div className="if-card overflow-hidden">
        {filtered.length === 0 ? (
          <EmptyState
            icon={ShoppingBag}
            title="No purchase orders match"
            description="Try clearing your search or status filter."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 text-[11px] font-semibold uppercase tracking-wider text-[var(--if-text-secondary)]">
                  <th className="px-5 py-3">PO Number</th>
                  <th className="px-4 py-3">Vendor</th>
                  <th className="px-4 py-3 text-right">PO Amount</th>
                  <th className="px-4 py-3 text-right">Previously Invoiced</th>
                  <th className="px-4 py-3 text-right">Remaining Balance</th>
                  <th className="px-4 py-3">Utilization</th>
                  <th className="px-4 py-3">Created</th>
                  <th className="px-5 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--if-border)]">
                {filtered.map((po) => {
                  const tot = Number(po.total_amount)
                  const used = Number(po.counted_billed_amount)
                  const pct = tot > 0 ? Math.min(100, Math.round((used / tot) * 100)) : 0
                  return (
                    <tr key={po.id} className="transition-colors hover:bg-[var(--if-bg-primary)]">
                      <td className="if-tabular px-5 py-3.5 font-semibold">
                        <div>{po.po_number}</div>
                        <div className="text-xs font-normal text-[var(--if-text-secondary)]">{po.description}</div>
                      </td>
                      <td className="px-4 py-3.5 text-[var(--if-text-primary)]">{po.vendor_name ?? po.vendor_code ?? '—'}</td>
                      <td className="if-tabular px-4 py-3.5 text-right">{formatMoney(po.total_amount, po.currency)}</td>
                      <td className="if-tabular px-4 py-3.5 text-right text-[var(--if-text-secondary)]">
                        {formatMoney(po.counted_billed_amount, po.currency)}
                      </td>
                      <td className="if-tabular px-4 py-3.5 text-right font-semibold">
                        {formatMoney(po.remaining_balance, po.currency)}
                      </td>
                      <td className="px-4 py-3.5">
                        <div className="flex items-center gap-2">
                          <div className="h-2 w-20 overflow-hidden rounded-full bg-[var(--if-bg-secondary)]">
                            <div style={{ width: `${pct}%` }} className="h-full bg-[var(--if-accent)]" />
                          </div>
                          <span className="if-tabular text-xs text-[var(--if-text-secondary)]">{pct}%</span>
                        </div>
                      </td>
                      <td className="if-tabular px-4 py-3.5 text-xs text-[var(--if-text-secondary)]">{po.po_date}</td>
                      <td className="px-5 py-3.5">
                        <StatusBadge value={po.status} />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
