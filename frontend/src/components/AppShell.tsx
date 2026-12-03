import { useState, type ReactNode } from 'react'
import { motion } from 'motion/react'
import { AppSidebar } from './AppSidebar'
import { TopNavigation, type BreadcrumbItem } from './TopNavigation'

export function AppShell({
  breadcrumbs,
  title,
  subtitle,
  onLogout,
  children,
}: {
  breadcrumbs: BreadcrumbItem[]
  title: string
  subtitle?: string
  onLogout: () => void
  children: ReactNode
}) {
  const [mobileOpen, setMobileOpen] = useState(false)

  return (
    <div className="min-h-screen bg-[var(--if-bg-primary)] text-[var(--if-text-primary)] lg:flex">
      {/* Fixed Desktop Sidebar */}
      <aside className="hidden shrink-0 lg:sticky lg:top-0 lg:block lg:h-screen">
        <AppSidebar onLogout={onLogout} />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#101828]/50 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <div className="relative z-50 h-full shadow-2xl">
            <AppSidebar
              onLogout={onLogout}
              onNavigate={() => setMobileOpen(false)}
              mobileClose={() => setMobileOpen(false)}
            />
          </div>
        </div>
      )}

      {/* Workspace Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <TopNavigation
          breadcrumbs={breadcrumbs}
          title={title}
          subtitle={subtitle}
          onOpenMobileMenu={() => setMobileOpen(true)}
        />

        <motion.main
          key={title}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
          className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8"
        >
          {children}
        </motion.main>
      </div>
    </div>
  )
}
