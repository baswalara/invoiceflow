import type { LucideIcon } from 'lucide-react'

export function MetricCard({
  label,
  value,
  description,
  icon: Icon,
  tone = 'neutral',
}: {
  label: string
  value: string | number
  description: string
  icon: LucideIcon
  tone?: 'neutral' | 'teal' | 'success' | 'warning' | 'danger'
}) {
  const iconTone = {
    neutral: 'bg-[var(--if-bg-secondary)] text-[var(--if-text-primary)]',
    teal: 'bg-[var(--if-accent-light)] text-[var(--if-accent-text)]',
    success: 'bg-[var(--if-success-bg)] text-[var(--if-success-text)]',
    warning: 'bg-[var(--if-warning-bg)] text-[var(--if-warning-text)]',
    danger: 'bg-[var(--if-danger-bg)] text-[var(--if-danger-text)]',
  }[tone]

  const valueTone = {
    neutral: 'text-[var(--if-text-primary)]',
    teal: 'text-[var(--if-text-primary)]',
    success: 'text-[var(--if-success-text)]',
    warning: 'text-[var(--if-warning-text)]',
    danger: 'text-[var(--if-danger-text)]',
  }[tone]

  return (
    <div className="if-card p-4.5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-[var(--if-text-secondary)]">{label}</span>
        <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ${iconTone}`}>
          <Icon className="h-3.5 w-3.5" aria-hidden="true" />
        </span>
      </div>
      <div className={`if-tabular if-display mt-2.5 text-2xl font-semibold ${valueTone}`}>
        {value}
      </div>
      <div className="mt-1 truncate text-[11.5px] text-[var(--if-text-secondary)]">{description}</div>
    </div>
  )
}
