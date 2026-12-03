import { Link } from 'react-router-dom'
import { ChevronRight, FileUp, Menu } from 'lucide-react'

export interface BreadcrumbItem {
  label: string
  to?: string
}

export function TopNavigation({
  breadcrumbs,
  title,
  subtitle,
  onOpenMobileMenu,
}: {
  breadcrumbs: BreadcrumbItem[]
  title: string
  subtitle?: string
  onOpenMobileMenu: () => void
}) {
  return (
    <header className="if-header-glass sticky top-0 z-20 border-b border-[var(--if-border)]">
      <div className="mx-auto flex min-h-16 max-w-7xl items-center justify-between gap-4 px-4 py-2.5 sm:px-6 lg:px-8">
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            aria-label="Open navigation menu"
            onClick={onOpenMobileMenu}
            className="rounded-lg p-2 text-[var(--if-text-secondary)] hover:bg-[var(--if-bg-secondary)] lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="min-w-0">
            <nav aria-label="Breadcrumb" className="flex items-center gap-1 text-[11px] font-medium text-[var(--if-text-secondary)]">
              {breadcrumbs.map((crumb, idx) => (
                <span key={`${crumb.label}-${idx}`} className="flex items-center gap-1">
                  {idx > 0 && <ChevronRight className="h-3 w-3 text-[var(--if-text-muted)]" aria-hidden="true" />}
                  {crumb.to ? (
                    <Link to={crumb.to} className="hover:text-[var(--if-text-primary)]">
                      {crumb.label}
                    </Link>
                  ) : (
                    <span className="text-[var(--if-text-primary)]">{crumb.label}</span>
                  )}
                </span>
              ))}
            </nav>
            <div className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
              <h1 className="if-display truncate text-[17px] font-semibold text-[var(--if-text-primary)]">
                {title}
              </h1>
              {subtitle && (
                <p className="hidden truncate text-xs text-[var(--if-text-secondary)] sm:block">
                  {subtitle}
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-3">
          <Link
            to="/process"
            className="if-pressable inline-flex items-center gap-1.5 rounded-lg bg-[var(--if-accent)] px-3.5 py-2 text-[13px] font-semibold text-white shadow-xs hover:bg-[var(--if-accent-hover)]"
          >
            <FileUp className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Process Invoice</span>
          </Link>
          <div
            title="Demo Reviewer"
            className="hidden h-8 w-8 items-center justify-center rounded-full border border-[var(--if-border)] bg-[var(--if-bg-secondary)] text-xs font-semibold text-[var(--if-text-primary)] sm:flex"
          >
            DR
          </div>
        </div>
      </div>
    </header>
  )
}
