import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  MinusCircle,
  XCircle,
} from 'lucide-react'

type BadgeVariant = 'success' | 'warning' | 'danger' | 'neutral' | 'teal'

const VARIANT_STYLES: Record<BadgeVariant, string> = {
  success:
    'bg-[var(--if-success-bg)] text-[var(--if-success-text)] border-[var(--if-success-border)]',
  warning:
    'bg-[var(--if-warning-bg)] text-[var(--if-warning-text)] border-[var(--if-warning-border)]',
  danger:
    'bg-[var(--if-danger-bg)] text-[var(--if-danger-text)] border-[var(--if-danger-border)]',
  neutral:
    'bg-[var(--if-neutral-bg)] text-[var(--if-neutral-text)] border-[var(--if-neutral-border)]',
  teal:
    'bg-[var(--if-accent-light)] text-[var(--if-accent-text)] border-[#13B8A6]/30',
}

function resolveVariant(value: string): { variant: BadgeVariant; icon: typeof CheckCircle2 } {
  switch (value) {
    case 'APPROVE':
    case 'APPROVED':
    case 'PASS':
    case 'ACCEPTED':
    case 'OPEN':
    case 'COMPLETED':
      return { variant: 'success', icon: CheckCircle2 }
    case 'REVIEW':
    case 'REVIEW REQUIRED':
    case 'WARNING':
    case 'PENDING':
    case 'OVERRIDDEN':
    case 'CLOSED':
    case 'INTERRUPTED':
      return { variant: 'warning', icon: AlertTriangle }
    case 'REJECT':
    case 'REJECTED':
    case 'FAIL':
    case 'BLOCKED':
    case 'CANCELLED':
    case 'FAILED':
      return { variant: 'danger', icon: XCircle }
    case 'RUNNING':
    case 'IN_PROGRESS':
      return { variant: 'teal', icon: Loader2 }
    case 'QUEUED':
    case 'WAITING':
      return { variant: 'neutral', icon: Clock }
    default:
      return { variant: 'neutral', icon: MinusCircle }
  }
}

export function StatusBadge({ value, label }: { value: string; label?: string }) {
  const { variant, icon: Icon } = resolveVariant(value)
  const spinning = value === 'RUNNING' || value === 'IN_PROGRESS'
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${VARIANT_STYLES[variant]}`}
    >
      <Icon className={`h-3 w-3 shrink-0 ${spinning ? 'animate-spin' : ''}`} aria-hidden="true" />
      <span>{label ?? value}</span>
    </span>
  )
}
