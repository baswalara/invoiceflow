import { useRef, useState, type DragEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { CheckCircle2, FileText, RefreshCw, ScanText, ShieldCheck, Trash2, UploadCloud } from 'lucide-react'
import { api, ApiError } from '../api/client'

const MAX_BYTES = 10 * 1024 * 1024

export function ProcessInvoicePage() {
  const navigate = useNavigate()
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [dragging, setDragging] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [uploadProgress, setUploadProgress] = useState<number>(0)
  const [error, setError] = useState<string | null>(null)

  function selectFile(candidate: File | null) {
    setError(null)
    setUploadProgress(0)
    if (!candidate) {
      setFile(null)
      return
    }
    if (!candidate.name.toLowerCase().endsWith('.pdf')) {
      setError('Unsupported format. Please select a .pdf file.')
      setFile(null)
      return
    }
    if (candidate.size > MAX_BYTES) {
      setError('File exceeds the 10 MB maximum upload limit.')
      setFile(null)
      return
    }
    setFile(candidate)
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault()
    setDragging(false)
    selectFile(e.dataTransfer.files?.[0] ?? null)
  }

  async function handleSubmit() {
    if (!file || submitting) return
    setError(null)
    setSubmitting(true)
    setUploadProgress(0)
    try {
      const res = await api.uploadInvoiceWithProgress(file, (pct) => setUploadProgress(pct))
      navigate(`/runs/${res.run_id}`)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Upload failed. Please try again.')
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="if-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="if-display text-lg font-semibold text-[var(--if-text-primary)]">
              Upload Vendor Invoice PDF
            </h2>
            <p className="mt-0.5 text-xs text-[var(--if-text-secondary)]">
              PDF only · Up to 10 MB · Up to 10 pages · Native text &amp; scanned OCR supported
            </p>
          </div>
          <span className="rounded-full bg-[var(--if-accent-light)] px-2.5 py-0.5 text-[11px] font-semibold text-[var(--if-accent-text)]">
            Private Storage
          </span>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          className={`mt-5 flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-9 text-center transition-all ${
            dragging
              ? 'border-[var(--if-accent)] bg-[var(--if-accent-light)]/40'
              : 'border-[var(--if-border-strong)] bg-[var(--if-bg-primary)]/70 hover:border-[var(--if-accent)]'
          }`}
        >
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[var(--if-accent-light)] text-[var(--if-accent-text)]">
            <UploadCloud className="h-5 w-5" aria-hidden="true" />
          </div>
          <p className="mt-3 text-sm font-semibold text-[var(--if-text-primary)]">
            Drag and drop your invoice PDF here
          </p>
          <p className="mt-1 text-xs text-[var(--if-text-secondary)]">
            or browse from your computer
          </p>

          <input
            ref={inputRef}
            type="file"
            accept=".pdf,application/pdf"
            className="sr-only"
            aria-label="Choose PDF file"
            onChange={(e) => selectFile(e.target.files?.[0] ?? null)}
          />
          <button
            type="button"
            disabled={submitting}
            onClick={() => inputRef.current?.click()}
            className="if-pressable mt-4 rounded-lg border border-[var(--if-border-strong)] bg-white px-4 py-2 text-xs font-semibold text-[var(--if-text-primary)] shadow-2xs hover:bg-[var(--if-bg-primary)] disabled:opacity-50"
          >
            Browse files
          </button>
        </div>

        {file && (
          <div className="mt-4 rounded-xl border border-[var(--if-border)] bg-[var(--if-bg-primary)] p-4">
            <div className="flex items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--if-accent-light)] text-[var(--if-accent-text)]">
                  <FileText className="h-4 w-4" aria-hidden="true" />
                </div>
                <div className="min-w-0">
                  <div className="truncate text-sm font-semibold text-[var(--if-text-primary)]">
                    {file.name}
                  </div>
                  <div className="if-tabular text-xs text-[var(--if-text-secondary)]">
                    {(file.size / 1024).toFixed(1)} KB · Ready for processing
                  </div>
                </div>
              </div>

              {!submitting && (
                <div className="flex shrink-0 items-center gap-2">
                  <button
                    type="button"
                    onClick={() => inputRef.current?.click()}
                    className="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium text-[var(--if-text-secondary)] hover:bg-white hover:text-[var(--if-text-primary)]"
                  >
                    <RefreshCw className="h-3 w-3" aria-hidden="true" />
                    <span>Replace</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => selectFile(null)}
                    className="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-medium text-[var(--if-danger-text)] hover:bg-white"
                  >
                    <Trash2 className="h-3 w-3" aria-hidden="true" />
                    <span>Remove</span>
                  </button>
                </div>
              )}
            </div>

            {submitting && (
              <div className="mt-3">
                <div className="flex items-center justify-between text-[11px] font-medium text-[var(--if-text-secondary)]">
                  <span>Uploading to secure storage...</span>
                  <span className="if-tabular">{uploadProgress}%</span>
                </div>
                <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[var(--if-bg-secondary)]">
                  <div
                    style={{ width: `${uploadProgress}%` }}
                    className="h-full bg-[var(--if-accent)] transition-all duration-150"
                  />
                </div>
              </div>
            )}
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-[var(--if-danger-border)] bg-[var(--if-danger-bg)] px-4 py-2.5 text-xs font-medium text-[var(--if-danger-text)]"
          >
            {error}
          </div>
        )}

        <div className="mt-5 flex items-center justify-end border-t border-[var(--if-border)] pt-4">
          <button
            type="button"
            disabled={!file || submitting}
            onClick={handleSubmit}
            className="if-pressable rounded-lg bg-[var(--if-accent)] px-5 py-2.5 text-sm font-semibold text-white shadow-xs hover:bg-[var(--if-accent-hover)] disabled:cursor-not-allowed disabled:opacity-45"
          >
            {submitting ? 'Processing...' : 'Process Invoice'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="if-card p-4">
          <ScanText className="h-4 w-4 text-[var(--if-accent)]" aria-hidden="true" />
          <div className="mt-2 text-xs font-semibold text-[var(--if-text-primary)]">Extraction + OCR</div>
          <p className="mt-0.5 text-[11.5px] text-[var(--if-text-secondary)]">
            PyMuPDF native text with automatic Tesseract OCR fallback.
          </p>
        </div>
        <div className="if-card p-4">
          <ShieldCheck className="h-4 w-4 text-[var(--if-accent)]" aria-hidden="true" />
          <div className="mt-2 text-xs font-semibold text-[var(--if-text-primary)]">Vendor &amp; Duplicates</div>
          <p className="mt-0.5 text-[11.5px] text-[var(--if-text-secondary)]">
            Tax ID / alias match plus SHA-256 and invoice-number checks.
          </p>
        </div>
        <div className="if-card p-4">
          <CheckCircle2 className="h-4 w-4 text-[var(--if-accent)]" aria-hidden="true" />
          <div className="mt-2 text-xs font-semibold text-[var(--if-text-primary)]">PO &amp; Split Balance</div>
          <p className="mt-0.5 text-[11.5px] text-[var(--if-text-secondary)]">
            Cumulative Decimal reconciliation with tolerance thresholds.
          </p>
        </div>
      </div>
    </div>
  )
}
