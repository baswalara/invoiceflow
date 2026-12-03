import { useEffect, useState } from 'react'
import { MotionConfig } from 'motion/react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { api } from './api/client'
import { AppShell } from './components/AppShell'
import type { BreadcrumbItem } from './components/TopNavigation'
import { HistoryPage } from './pages/HistoryPage'
import { LoginPage } from './pages/LoginPage'
import { OverviewPage } from './pages/OverviewPage'
import { ProcessInvoicePage } from './pages/ProcessInvoicePage'
import { PurchaseOrdersPage } from './pages/PurchaseOrdersPage'
import { RunDetailPage } from './pages/RunDetailPage'
import { SettingsPage } from './pages/SettingsPage'
import { VendorsPage } from './pages/VendorsPage'

const PAGE_META: Record<
  string,
  { title: string; subtitle: string; breadcrumbs: BreadcrumbItem[] }
> = {
  '/': {
    title: 'Overview',
    subtitle: 'Persisted AP metrics and recent runs',
    breadcrumbs: [{ label: 'Workspace' }, { label: 'Overview' }],
  },
  '/process': {
    title: 'Process Invoice',
    subtitle: 'Upload a vendor PDF to run the decision pipeline',
    breadcrumbs: [{ label: 'Workspace', to: '/' }, { label: 'Process Invoice' }],
  },
  '/history': {
    title: 'Invoice History',
    subtitle: 'Search, filter, and audit all processed runs',
    breadcrumbs: [{ label: 'Workspace', to: '/' }, { label: 'Invoice History' }],
  },
  '/purchase-orders': {
    title: 'Purchase Orders',
    subtitle: 'PO master and cumulative remaining balances',
    breadcrumbs: [{ label: 'Procurement' }, { label: 'Purchase Orders' }],
  },
  '/vendors': {
    title: 'Vendors',
    subtitle: 'Approved, pending, and blocked vendor master',
    breadcrumbs: [{ label: 'Procurement' }, { label: 'Vendors' }],
  },
  '/settings': {
    title: 'Settings',
    subtitle: 'Active policy thresholds and runtime limits',
    breadcrumbs: [{ label: 'System' }, { label: 'Settings' }],
  },
}

function AuthenticatedApp({ onLogout }: { onLogout: () => void }) {
  const location = useLocation()
  const meta = location.pathname.startsWith('/runs/')
    ? {
        title: 'Invoice Run Detail',
        subtitle: 'Live timeline, PO reconciliation, and validation evidence',
        breadcrumbs: [
          { label: 'Workspace', to: '/' },
          { label: 'Invoice History', to: '/history' },
          { label: 'Run Detail' },
        ],
      }
    : PAGE_META[location.pathname] ?? {
        title: 'InvoiceFlow',
        subtitle: '',
        breadcrumbs: [{ label: 'InvoiceFlow' }],
      }

  return (
    <AppShell
      breadcrumbs={meta.breadcrumbs}
      title={meta.title}
      subtitle={meta.subtitle}
      onLogout={onLogout}
    >
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/process" element={<ProcessInvoicePage />} />
        <Route path="/runs/:runId" element={<RunDetailPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/purchase-orders" element={<PurchaseOrdersPage />} />
        <Route path="/vendors" element={<VendorsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppShell>
  )
}

export default function App() {
  const [authState, setAuthState] = useState<'checking' | 'authenticated' | 'unauthenticated'>('checking')

  useEffect(() => {
    api
      .me()
      .then(() => setAuthState('authenticated'))
      .catch(() => setAuthState('unauthenticated'))
  }, [])

  async function handleLogout() {
    await api.logout().catch(() => {})
    setAuthState('unauthenticated')
  }

  if (authState === 'checking') {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--if-bg-primary)] text-xs font-medium text-[var(--if-text-secondary)]">
        Checking session...
      </div>
    )
  }

  if (authState === 'unauthenticated') {
    return <LoginPage onSuccess={() => setAuthState('authenticated')} />
  }

  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <AuthenticatedApp onLogout={handleLogout} />
      </BrowserRouter>
    </MotionConfig>
  )
}
