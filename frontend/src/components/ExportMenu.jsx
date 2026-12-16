import { useEffect, useRef } from 'react'
import { ChevronDown, ClipboardCopy, Download, FileJson, FileText, ListChecks, Mail, Printer } from 'lucide-react'
import { exportDocx } from '../lib/api.js'
import { copyToClipboard, downloadBlob, downloadJSON, downloadMarkdown, mailtoQuestions, toMarkdown } from '../lib/export.js'

export default function ExportMenu({ srs, onToast }) {
  const menu = useRef(null)
  const meta = srs.meta || {}
  const date = meta.date || new Date().toISOString().slice(0, 10)
  const slug = String(meta.category || 'project').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '')
  const base = `briefready-${slug}-${date}`

  const close = () => { if (menu.current) menu.current.open = false }
  const run = async (action, message) => {
    close()
    try {
      await action()
      onToast(message)
    } catch (failure) {
      onToast(failure?.message || 'That did not work')
    }
  }

  useEffect(() => {
    const onDown = (event) => { if (menu.current?.open && !menu.current.contains(event.target)) menu.current.open = false }
    const onKey = (event) => {
      if (event.key === 'Escape' && menu.current?.open) {
        menu.current.open = false
        menu.current.querySelector('summary')?.focus()
      }
    }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [])

  return (
    <details ref={menu} className="relative">
      <summary className="btn-primary !list-none cursor-pointer text-xs [&::-webkit-details-marker]:hidden" title="Export the brief, estimate and risks">
        <Download size={14} aria-hidden="true" /> Export <ChevronDown size={12} aria-hidden="true" />
      </summary>
      <div className="absolute right-0 z-30 mt-2 w-64 rounded-2xl border border-line/80 bg-paper p-1.5 shadow-lift">
        <button onClick={() => run(async () => downloadBlob(await exportDocx(srs), `${base}.docx`), 'Word document downloaded')} className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs text-ink transition hover:bg-cream">
          <FileText size={14} className="text-accent" aria-hidden="true" /> Word document (.docx)
        </button>
        <button onClick={() => { close(); window.print() }} className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs text-ink transition hover:bg-cream">
          <Printer size={14} className="text-muted" aria-hidden="true" /> Print / save as PDF
        </button>
        <button onClick={() => run(async () => downloadMarkdown(toMarkdown(srs), `${base}.md`), 'Markdown downloaded')} className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs text-ink transition hover:bg-cream">
          <Download size={14} className="text-muted" aria-hidden="true" /> Markdown (.md)
        </button>
        <button onClick={() => run(async () => downloadJSON(srs, `${base}.json`), 'JSON downloaded')} className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs text-ink transition hover:bg-cream">
          <FileJson size={14} className="text-muted" aria-hidden="true" /> JSON (.json)
        </button>
        <div className="my-1 h-px bg-line/70" />
        <button onClick={() => run(() => copyToClipboard(toMarkdown(srs)), 'Brief copied as Markdown')} className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs text-ink transition hover:bg-cream">
          <ClipboardCopy size={14} className="text-muted" aria-hidden="true" /> Copy as Markdown
        </button>
        {srs.clientQuestions?.length > 0 && (
          <>
            <button onClick={() => run(() => copyToClipboard(srs.clientQuestions.map((question, index) => `${index + 1}. ${question}`).join('\n')), 'Questions copied')} className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs text-ink transition hover:bg-cream">
              <ListChecks size={14} className="text-muted" aria-hidden="true" /> Copy open questions
            </button>
            <a href={mailtoQuestions(srs)} onClick={close} className="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-xs text-ink transition hover:bg-cream">
              <Mail size={14} className="text-muted" aria-hidden="true" /> Email the questions
            </a>
          </>
        )}
      </div>
    </details>
  )
}
