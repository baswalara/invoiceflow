import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { StatusBadge } from './components/StatusBadge'
import { EvidencePanel } from './components/EvidencePanel'

describe('InvoiceFlow UI primitives', () => {
  it('renders semantic StatusBadge with explicit text', () => {
    render(<StatusBadge value="APPROVE" />)
    expect(screen.getByText('APPROVE')).toBeInTheDocument()
  })

  it('shows missing fields explicitly as Not found in EvidencePanel', () => {
    render(
      <EvidencePanel
        extractionMethod="NATIVE_TEXT"
        extractedData={{
          vendor_name: { value: 'Acme Services Pvt Ltd', confidence: 0.96, source: 'native_text', page: 1, evidence: 'Acme Services Pvt Ltd' },
          invoice_number: { value: null, confidence: 0, source: 'not_found', page: null, evidence: null },
        }}
      />,
    )
    expect(screen.getAllByText('Acme Services Pvt Ltd').length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText('Not found').length).toBeGreaterThanOrEqual(1)
  })
})
