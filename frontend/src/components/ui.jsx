import { useEffect, useState } from 'react'
import { Check } from 'lucide-react'
import { SOURCE_LABELS } from '../lib/labels.js'

const SOURCE_DOT = {
  'Original request': 'bg-confirmed',
  'Client answer': 'bg-accent',
  'To be confirmed': 'bg-unclear',
  'Added manually': 'bg-muted/60',
}

const PRIORITY_STYLES = {
  high: 'bg-missing',
  medium: 'bg-unclear',
  low: 'bg-accent',
}

export function SourceTag({ source }) {
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-[11px] font-medium text-muted">
      <span className={`h-1.5 w-1.5 rounded-full ${SOURCE_DOT[source] || SOURCE_DOT['To be confirmed']}`} aria-hidden="true" />
      {SOURCE_LABELS[source] || SOURCE_LABELS['To be confirmed']}
    </span>
  )
}

export function PriorityDot({ priority, withLabel = false }) {
  return (
    <span title={`${priority || 'medium'} priority`} className="inline-flex items-center gap-1.5">
      <span className={`inline-block h-1.5 w-1.5 shrink-0 rounded-full ${PRIORITY_STYLES[priority] || PRIORITY_STYLES.medium}`} aria-hidden="true" />
      {withLabel && <span className="text-[11px] capitalize text-muted">{priority || 'medium'}</span>}
    </span>
  )
}

export function EditableText({ value, onCommit, as: Tag = 'p', className = '', inputClassName = '', multiline = false }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(value || '')
  const label = typeof value === 'string' ? value.slice(0, 60) : 'this field'

  useEffect(() => {
    setDraft(value || '')
  }, [value])

  const commit = () => {
    setEditing(false)
    const next = draft.trim()
    if (next !== (value || '')) onCommit?.(next)
  }

  const begin = (event) => {
    event.preventDefault()
    event.stopPropagation()
    setEditing(true)
  }

  if (editing) {
    const shared = `w-full rounded-lg border border-accent/60 bg-paper px-2.5 py-1.5 text-ink outline-none ${inputClassName}`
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
    <Tag
      role="button"
      tabIndex={0}
      aria-label={`Edit: ${label}`}
      title="Click to edit"
      onClick={begin}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') begin(event)
      }}
      className={`editable ${className}`}
    >
      {value}
    </Tag>
  )
}

export function Toast({ message }) {
  if (!message) return null
  return (
    <div role="status" aria-live="polite" className="no-print fixed bottom-4 left-4 right-4 z-[100] flex animate-rise items-center gap-2.5 rounded-xl border border-line/80 bg-paper px-4 py-3 text-sm font-medium text-ink shadow-lift sm:bottom-6 sm:left-auto sm:right-6 sm:max-w-sm">
      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-accentSoft text-accent"><Check size={14} aria-hidden="true" /></span>
      {message}
    </div>
  )
}
