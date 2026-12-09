import { useEffect, useState } from 'react'
import { Check, Pencil } from 'lucide-react'
import { FRIENDLY_LABELS, SOURCE_LABELS } from '../lib/labels.js'

const STATUS_STYLES = {
  confirmed: 'status-confirmed',
  unclear: 'status-unclear',
  missing: 'status-missing',
}

export function StatusBadge({ label }) {
  return (
    <span className={`chip ${STATUS_STYLES[label] || 'status-missing'}`} title={FRIENDLY_LABELS[label]}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label || 'missing'}
    </span>
  )
}

const SOURCE_STYLES = {
  'Original request': 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  'Client answer': 'bg-teal-50 text-teal-800 ring-teal-200',
  'To be confirmed': 'bg-amber-50 text-amber-800 ring-amber-200',
}

export function SourceBadge({ source }) {
  const style = SOURCE_STYLES[source] || SOURCE_STYLES['To be confirmed']
  return <span className={`inline-flex whitespace-nowrap rounded-full px-2 py-0.5 text-[10px] font-semibold ring-1 ${style}`}>{SOURCE_LABELS[source] || SOURCE_LABELS['To be confirmed']}</span>
}

const PRIORITY_STYLES = {
  high: 'bg-missing',
  medium: 'bg-unclear',
  low: 'bg-accent',
}

export function PriorityDot({ priority }) {
  return <span title={`${priority || 'medium'} priority`} className={`inline-block h-1.5 w-1.5 shrink-0 rounded-full ${PRIORITY_STYLES[priority] || PRIORITY_STYLES.medium}`} />
}

export function EditableText({ value, onCommit, as: Tag = 'p', className = '', inputClassName = '', multiline = false }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(value || '')

  useEffect(() => {
    setDraft(value || '')
  }, [value])

  const commit = () => {
    setEditing(false)
    const next = draft.trim()
    if (next !== (value || '')) onCommit?.(next)
  }

  if (editing) {
    const shared = `w-full rounded-md border border-accent bg-white px-2 py-1 text-ink outline-none ${inputClassName}`
    if (multiline) {
      return (
        <textarea
          autoFocus
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onBlur={commit}
          onKeyDown={(event) => {
            if (event.key === 'Escape') {
              setDraft(value || '')
              setEditing(false)
            }
            if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) commit()
          }}
          rows={Math.max(2, draft.length / 90)}
          className={shared}
        />
      )
    }
    return (
      <input
        autoFocus
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        onBlur={commit}
        onKeyDown={(event) => {
          if (event.key === 'Enter') commit()
          if (event.key === 'Escape') {
            setDraft(value || '')
            setEditing(false)
          }
        }}
        className={shared}
      />
    )
  }

  return (
    <Tag onClick={(event) => { event.preventDefault(); event.stopPropagation(); setEditing(true) }} title="Click to edit" className={`editable group/edit relative ${className}`}>
      {value}
      <Pencil size={11} className="ml-1 inline align-baseline text-accent opacity-0 transition group-hover/edit:opacity-100" />
    </Tag>
  )
}

export function Toast({ message }) {
  if (!message) return null
  return (
    <div className="no-print fixed bottom-6 right-6 z-[100] flex animate-rise items-center gap-2 rounded-xl border border-accent/25 bg-paper px-4 py-3 text-sm font-medium text-ink shadow-paper">
      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-accent/10 text-accent"><Check size={14} /></span>
      {message}
    </div>
  )
}

export function SectionHeading({ eyebrow, title, description }) {
  return (
    <div className="mb-6">
      <div className="eyebrow">{eyebrow}</div>
      <h2 className="mt-2 font-serif text-3xl font-semibold tracking-tight text-ink">{title}</h2>
      {description && <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">{description}</p>}
    </div>
  )
}
