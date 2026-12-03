export type Recommendation = 'APPROVE' | 'REVIEW' | 'REJECT'
export type ProcessingStatus = 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'INTERRUPTED'
export type HumanDisposition = 'PENDING' | 'ACCEPTED' | 'REJECTED' | 'OVERRIDDEN'

export interface ExtractedField {
  value: string | null
  confidence: number
  source: 'native_text' | 'ocr' | 'not_found'
  page: number | null
  evidence: string | null
}

export interface RunEvent {
  id: string
  stage_code: string
  stage_name: string
  status: 'WAITING' | 'IN_PROGRESS' | 'COMPLETED' | 'FAILED' | 'SKIPPED'
  message: string
  details: Record<string, unknown>
  created_at: string
  completed_at: string | null
}

export interface DecisionCheck {
  code: string
  label: string
  status: 'PASS' | 'WARNING' | 'FAIL' | 'NOT_CHECKED'
  message: string
  evidence: Record<string, unknown>
}

export interface VendorSummary {
  id: string
  vendor_code: string
  legal_name: string
  aliases: string[]
  tax_id_masked: string | null
  status: 'APPROVED' | 'PENDING' | 'BLOCKED'
  allowed_currencies: string[]
}

export interface PurchaseOrderSummary {
  id: string
  po_number: string
  vendor_id: string
  vendor_code: string | null
  vendor_name: string | null
  currency: string
  total_amount: string
  counted_billed_amount: string
  remaining_balance: string
  status: 'OPEN' | 'CLOSED' | 'CANCELLED'
  po_date: string
  description: string
  tolerance_amount: string
  tolerance_percent: string
}

export interface POComparison {
  po_id: string | null
  po_number: string | null
  po_status: string | null
  currency: string | null
  po_total: string | null
  previously_counted: string | null
  remaining_before: string | null
  invoice_total: string | null
  tolerance: string | null
  remaining_after: string | null
}

export interface RunDetail {
  id: string
  original_filename: string
  file_sha256: string
  file_size_bytes: number
  page_count: number | null
  processing_status: ProcessingStatus
  recommendation: Recommendation | null
  recommendation_summary: string | null
  reason_codes: string[]
  decision_checks: DecisionCheck[]
  extracted_data: Record<string, unknown> | null
  extraction_method: string | null
  matched_vendor: VendorSummary | null
  matched_po: PurchaseOrderSummary | null
  po_comparison: POComparison | null
  human_disposition: HumanDisposition
  human_review_note: string | null
  human_reviewed_by: string | null
  human_reviewed_at: string | null
  started_at: string | null
  completed_at: string | null
  processing_duration_ms: number | null
  error_message: string | null
  document_download_url: string | null
  events: RunEvent[]
  created_at: string
  updated_at: string
}

export interface RunListItem {
  id: string
  original_filename: string
  vendor_name: string | null
  invoice_number: string | null
  invoice_date: string | null
  currency: string | null
  total_amount: string | null
  matched_po_number: string | null
  recommendation: Recommendation | null
  human_disposition: HumanDisposition
  processing_status: ProcessingStatus
  created_at: string
}

export interface RunListResponse {
  items: RunListItem[]
  total: number
  page: number
  page_size: number
}

export interface DashboardSummary {
  total_runs: number
  completed_runs: number
  failed_runs: number
  recommendations: Record<Recommendation, number>
  totals_by_currency: Record<string, string>
  recent_runs: RunListItem[]
}
