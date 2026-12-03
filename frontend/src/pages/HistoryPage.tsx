import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { History, Search } from 'lucide-react'
import { api, ApiError, formatMoney } from '../api/client'
import { EmptyState } from '../components/EmptyState'
import { StatusBadge } from '../components/StatusBadge'
import type { RunListItem } from '../types/api'

export function HistoryPage() {
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [recommendation, setRecommendation] = useState('')
  const [processingStatus, setProcessingStatus] = useState('')
  const [vendorFilter, setVendorFilter] = useState('')
  const [dateFilter, setDateFilter] = useState('')
  const [sortBy, setSortBy] = useState<'newest' | 'oldest' | 'amount_desc' | 'amount_asc'>('newest')
  const [page, setPage] = useState(1)
  const [allItems, setAllItems] = useState<RunListItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    api
      .listRuns({ page: 1, page_size: 100, sort: 'newest' })
      .then((res) => {
        if (active) {
          setAllItems(res.items)
          setError(null)
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof ApiError ? err.message : 'Failed to load history.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const vendorOptions = useMemo(() => {
    const names = new Set<string>()
    for (const r of allItems) {
      if (r.vendor_name) names.add(r.vendor_name)
    }
    return Array.from(names).sort()
  }, [allItems])

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    const list = allItems.filter((r) => {
      if (recommendation && r.recommendation !== recommendation) return false
      if (processingStatus && r.processing_status !== processingStatus) return false
      if (vendorFilter && r.vendor_name !== vendorFilter) return false
      if (dateFilter) {
        const createdDay = new Date(r.created_at).toISOString().slice(0, 10)
        if (createdDay !== dateFilter && r.invoice_date !== dateFilter) return false
      }
      if (q) {
        const hay = [r.original_filename, r.vendor_name, r.invoice_number, r.matched_po_number]
          .filter(Boolean)
          .join(' ')
          .toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })

    list.sort((a, b) => {
      if (sortBy === 'oldest') return new Date(a.created_at).getTime() - new Date(b.created_at).getTime()
      if (sortBy === 'amount_desc') return Number(b.total_amount ?? 0) - Number(a.total_amount ?? 0)
      if (sortBy === 'amount_asc') return Number(a.total_amount ?? 0) - Number(b.total_amount ?? 0)
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
    })
    return list
  }, [allItems, search, recommendation, processingStatus, vendorFilter, dateFilter, sortBy])

  const pageSize = 15
  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize))
  const paged = filtered.slice((page - 1) * pageSize, page * pageSize)

  return (
    <div className="space-y-4">
      <div className="if-card flex flex-wrap items-center gap-2.5 p-4">
        <div className="relative min-w-[200px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[var(--if-text-muted)]" aria-hidden="true" />
          <input
            type="search"
            aria-label="Search invoice history"
            value={search}
            onChange={(e) => {
              setPage(1)
              setSearch(e.target.value)
            }}
            placeholder="Search invoice #, vendor, PO, or filename..."
            className="w-full rounded-lg border border-[var(--if-border-strong)] bg-[var(--if-bg-primary)]/60 py-1.5 pl-9 pr-3 text-xs focus:border-[var(--if-accent)] focus:bg-white"
          />
        </div>

        <select
          aria-label="Filter by vendor"
          value={vendorFilter}
          onChange={(e) => {
            setPage(1)
            setVendorFilter(e.target.value)
          }}
          className="rounded-lg border border-[var(--if-border-strong)] bg-white px-2.5 py-1.5 text-xs"
        >
          <option value="">All vendors</option>
          {vendorOptions.map((v) => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by recommendation"
          value={recommendation}
          onChange={(e) => {
            setPage(1)
            setRecommendation(e.target.value)
          }}
          className="rounded-lg border border-[var(--if-border-strong)] bg-white px-2.5 py-1.5 text-xs"
        >
          <option value="">All decisions</option>
          <option value="APPROVE">APPROVE</option>
          <option value="REVIEW">REVIEW</option>
          <option value="REJECT">REJECT</option>
        </select>

        <select
          aria-label="Filter by processing status"
          value={processingStatus}
          onChange={(e) => {
            setPage(1)
            setProcessingStatus(e.target.value)
          }}
          className="rounded-lg border border-[var(--if-border-strong)] bg-white px-2.5 py-1.5 text-xs"
        >
          <option value="">All statuses</option>
          <option value="COMPLETED">COMPLETED</option>
          <option value="RUNNING">RUNNING</option>
          <option value="FAILED">FAILED</option>
          <option value="INTERRUPTED">INTERRUPTED</option>
        </select>

        <input
          type="date"
          aria-label="Filter by date"
          value={dateFilter}
          onChange={(e) => {
            setPage(1)
            setDateFilter(e.target.value)
          }}
          className="if-tabular rounded-lg border border-[var(--if-border-strong)] bg-white px-2.5 py-1.5 text-xs"
        />

        <select
          aria-label="Sort order"
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
          className="rounded-lg border border-[var(--if-border-strong)] bg-white px-2.5 py-1.5 text-xs"
        >
          <option value="newest">Newest first</option>
          <option value="oldest">Oldest first</option>
          <option value="amount_desc">Amount: High to low</option>
          <option value="amount_asc">Amount: Low to high</option>
        </select>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-[var(--if-danger-border)] bg-[var(--if-danger-bg)] p-4 text-sm text-[var(--if-danger-text)]">
          {error}
        </div>
      )}

      <div className="if-card overflow-hidden">
        {loading ? (
          <div className="p-6 text-xs text-[var(--if-text-secondary)]">Loading invoice runs...</div>
        ) : paged.length === 0 ? (
          <EmptyState
            icon={History}
            title="No matching invoice runs"
            description="Adjust your search or filter criteria, or upload a new invoice PDF to start a run."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--if-border)] bg-[var(--if-bg-primary)]/60 text-[11px] font-semibold uppercase tracking-wider text-[var(--if-text-secondary)]">
                  <th className="px-5 py-3">Invoice / File</th>
                  <th className="px-4 py-3">Vendor</th>
                  <th className="px-4 py-3">Invoice Date</th>
                  <th className="px-4 py-3">PO</th>
                  <th className="px-4 py-3 text-right">Amount</th>
                  <th className="px-4 py-3">Decision</th>
                  <th className="px-5 py-3">Human Review</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--if-border)]">
                {paged.map((r) => (
                  <tr
                    key={r.id}
                    onClick={() => navigate(`/runs/${r.id}`)}
                    className="cursor-pointer transition-colors hover:bg-[var(--if-bg-primary)]"
                  >
                    <td className="px-5 py-3">
                      <div className="font-semibold text-[var(--if-text-primary)]">{r.invoice_number ?? '—'}</div>
                      <div className="text-xs text-[var(--if-text-secondary)]">{r.original_filename}</div>
                    </td>
                    <td className="px-4 py-3 text-[var(--if-text-primary)]">{r.vendor_name ?? '—'}</td>
                    <td className="if-tabular px-4 py-3 text-xs text-[var(--if-text-secondary)]">
                      {r.invoice_date ?? '—'}
                    </td>
                    <td className="if-tabular px-4 py-3 text-[var(--if-text-secondary)]">{r.matched_po_number ?? '—'}</td>
                    <td className="if-tabular px-4 py-3 text-right font-semibold">
                      {formatMoney(r.total_amount, r.currency)}
                    </td>
                    <td className="px-4 py-3">
                      {r.recommendation ? <StatusBadge value={r.recommendation} /> : <StatusBadge value={r.processing_status} />}
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge value={r.human_disposition} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {filtered.length > 0 && (
          <div className="flex items-center justify-between border-t border-[var(--if-border)] px-5 py-3 text-xs text-[var(--if-text-secondary)]">
            <span className="if-tabular">
              Page {page} of {totalPages} ({filtered.length} runs)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="rounded-md border border-[var(--if-border-strong)] bg-white px-3 py-1 disabled:opacity-40"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
                className="rounded-md border border-[var(--if-border-strong)] bg-white px-3 py-1 disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
