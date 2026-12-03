import { useEffect, useMemo, useState } from 'react'
import { Building2, Search } from 'lucide-react'
import { api, ApiError, formatMoney } from '../api/client'
import { EmptyState } from '../components/EmptyState'
import { StatusBadge } from '../components/StatusBadge'
import type { RunListItem, VendorSummary } from '../types/api'

export function VendorsPage() {
  const [vendors, setVendors] = useState<VendorSummary[]>([])
  const [runs, setRuns] = useState<RunListItem[]>([])
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([api.listVendors(), api.listRuns({ page: 1, page_size: 100 })])
      .then(([v, r]) => {
        setVendors(v)
        setRuns(r.items)
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Failed to load vendors.'))
      .finally(() => setLoading(false))
  }, [])

  const statsByVendor = useMemo(() => {
    const map = new Map<string, { count: number; total: number; currency: string }>()
    for (const r of runs) {
      if (!r.vendor_name) continue
      const cur = map.get(r.vendor_name) ?? { count: 0, total: 0, currency: r.currency ?? 'INR' }
      cur.count += 1
      if (r.total_amount && !Number.isNaN(Number(r.total_amount))) {
        cur.total += Number(r.total_amount)
      }
      map.set(r.vendor_name, cur)
    }
    return map
  }, [runs])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    return vendors.filter((v) => {
      if (statusFilter && v.status !== statusFilter) return false
      if (q) {
        const hay = `${v.vendor_code} ${v.legal_name} ${v.aliases.join(' ')}`.toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })
  }, [vendors, search, statusFilter])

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
            aria-label="Search vendors"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search vendor name, code, or alias..."
            className="w-full rounded-lg border border-[var(--if-border-strong)] bg-[var(--if-bg-primary)]/60 py-1.5 pl-9 pr-3 text-xs focus:border-[var(--if-accent)] focus:bg-white"
          />
        </div>
        <select
          aria-label="Filter vendor status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-[var(--if-border-strong)] bg-white px-3 py-1.5 text-xs"
        >
          <option value="">All statuses</option>
          <option value="APPROVED">APPROVED</option>
          <option value="PENDING">PENDING</option>
          <option value="BLOCKED">BLOCKED</option>
        </select>
      </div>

      <div className="if-card overflow-hidden">
        {filtered.length === 0 ? (
          <EmptyState
            icon={Building2}
            title="No vendors match"
            description="Adjust your search or approval status filter."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 text-[11px] font-semibold uppercase tracking-wider text-[var(--if-text-secondary)]">
                  <th className="px-5 py-3">Vendor Name</th>
                  <th className="px-4 py-3">Vendor ID</th>
                  <th className="px-4 py-3">Tax ID</th>
                  <th className="px-4 py-3 text-right">Invoices</th>
                  <th className="px-4 py-3 text-right">Total Invoiced</th>
                  <th className="px-5 py-3">Approval Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--if-border)]">
                {filtered.map((v) => {
                  const stats = statsByVendor.get(v.legal_name)
                  return (
                    <tr key={v.id} className="transition-colors hover:bg-[var(--if-bg-primary)]">
                      <td className="px-5 py-3.5">
                        <div className="font-semibold text-[var(--if-text-primary)]">{v.legal_name}</div>
                        <div className="text-xs text-[var(--if-text-secondary)]">
                          {v.aliases.length > 0 ? `Aliases: ${v.aliases.join(', ')}` : 'No aliases'}
                        </div>
                      </td>
                      <td className="if-tabular px-4 py-3.5 font-medium text-[var(--if-text-secondary)]">
                        {v.vendor_code}
                      </td>
                      <td className="if-tabular px-4 py-3.5 text-xs text-[var(--if-text-secondary)]">
                        {v.tax_id_masked ?? '—'}
                      </td>
                      <td className="if-tabular px-4 py-3.5 text-right font-medium">
                        {stats?.count ?? 0}
                      </td>
                      <td className="if-tabular px-4 py-3.5 text-right font-semibold">
                        {stats ? formatMoney(stats.total.toFixed(2), stats.currency) : 'INR 0.00'}
                      </td>
                      <td className="px-5 py-3.5">
                        <StatusBadge value={v.status} />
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
