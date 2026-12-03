import { NavLink } from 'react-router-dom'
import {
  Building2,
  FileUp,
  History,
  LayoutDashboard,
  LogOut,
  Settings,
  ShoppingBag,
  X,
} from 'lucide-react'

const NAV_GROUPS = [
  {
    label: 'WORKSPACE',
    items: [
      { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
      { to: '/process', label: 'Process Invoice', icon: FileUp, end: false },
      { to: '/history', label: 'Invoice History', icon: History, end: false },
    ],
  },
  {
    label: 'PROCUREMENT',
    items: [
      { to: '/purchase-orders', label: 'Purchase Orders', icon: ShoppingBag, end: false },
      { to: '/vendors', label: 'Vendors', icon: Building2, end: false },
    ],
  },
  {
    label: 'SYSTEM',
    items: [
      { to: '/settings', label: 'Settings', icon: Settings, end: false },
    ],
  },
]

export function InvoiceFlowLogo() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#13B8A6]/15 ring-1 ring-[#13B8A6]/40">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M6 3.5h8.5L19 8v12.5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-16a1 1 0 0 1 1-1Z"
            stroke="#13B8A6"
            strokeWidth="1.8"
            strokeLinejoin="round"
          />
          <path d="M14 3.5V8h4.5" stroke="#13B8A6" strokeWidth="1.8" strokeLinejoin="round" />
          <path d="m8.5 14 2.2 2.2L15.5 11.5" stroke="#CCFBF1" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
      <div>
        <div className="text-[14px] font-semibold tracking-tight text-white">InvoiceFlow</div>
        <div className="text-[10.5px] font-medium text-[#94A3B8]">AP Automation</div>
      </div>
    </div>
  )
}

export function AppSidebar({
  onLogout,
  onNavigate,
  mobileClose,
}: {
  onLogout: () => void
  onNavigate?: () => void
  mobileClose?: () => void
}) {
  return (
    <div className="flex h-full w-60 flex-col bg-[#101828] text-[#CBD5E1]">
      {/* Brand Header */}
      <div className="flex h-16 items-center justify-between border-b border-white/[0.08] px-4">
        <InvoiceFlowLogo />
        {mobileClose && (
          <button
            type="button"
            aria-label="Close navigation"
            onClick={mobileClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/[0.08] hover:text-white lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Navigation Groups */}
      <nav aria-label="Main navigation" className="flex-1 space-y-5 overflow-y-auto px-3 py-5">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <div className="if-eyebrow px-3 pb-2 text-[10px] text-[#64748B]">{group.label}</div>
            <div className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      `if-pressable group relative flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium transition-colors ${
                        isActive
                          ? 'bg-[#13B8A6]/[0.14] text-[#CCFBF1]'
                          : 'text-[#CBD5E1] hover:bg-white/[0.06] hover:text-white'
                      }`
                    }
                  >
                    {({ isActive }) => (
                      <>
                        {isActive && (
                          <span
                            aria-hidden="true"
                            className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-r-full bg-[#13B8A6]"
                          />
                        )}
                        <Icon
                          className={`h-4 w-4 shrink-0 ${
                            isActive ? 'text-[#13B8A6]' : 'text-[#94A3B8] group-hover:text-white'
                          }`}
                          aria-hidden="true"
                        />
                        <span>{item.label}</span>
                      </>
                    )}
                  </NavLink>
                )
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Profile + Sign Out Footer */}
      <div className="border-t border-white/[0.08] p-3">
        <div className="flex items-center justify-between gap-2 rounded-lg bg-white/[0.04] px-2.5 py-2">
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#13B8A6]/20 text-[11px] font-semibold text-[#CCFBF1] ring-1 ring-[#13B8A6]/40">
              DR
            </div>
            <div className="min-w-0">
              <div className="truncate text-xs font-medium text-white">Demo Reviewer</div>
              <div className="truncate text-[10.5px] text-[#94A3B8]">AP Operations</div>
            </div>
          </div>
          <button
            type="button"
            onClick={onLogout}
            title="Sign out"
            aria-label="Sign out"
            className="if-pressable rounded-md p-1.5 text-[#94A3B8] hover:bg-white/[0.08] hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>
    </div>
  )
}
