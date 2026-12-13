import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, Check, ChevronDown, ClipboardCopy, Download, FileJson, FileText, ListChecks, Mail, Plus, Printer, Undo2, X } from 'lucide-react'
import { READINESS, SECTION_LABELS } from '../lib/labels.js'
import { exportDocx } from '../lib/api.js'
import { copyToClipboard, downloadBlob, downloadJSON, downloadMarkdown, mailtoQuestions, toMarkdown } from '../lib/export.js'
import { EditableText, PriorityDot, SourceTag } from './ui.jsx'
import TimelineChart from './TimelineChart.jsx'

const TBC = 'To be confirmed'
const MANUAL = 'Added manually'
const stripTbc = (text) => text.replace(/^to be confirmed:\s*/i, '')
const isOpen = (item) => item.source === TBC

function ReadinessStrip({ readiness }) {
  if (!readiness) return null
  const level = READINESS[readiness.level] || READINESS.not_ready
  return (
    <div className="avoid-break flex flex-wrap items-center gap-x-4 gap-y-2 text-xs">
      <span className="font-semibold text-ink">{level.label}</span>
      <div className="h-1.5 w-36 overflow-hidden rounded-full bg-line" role="progressbar" aria-valuenow={readiness.score} aria-valuemin={0} aria-valuemax={100} aria-label="Estimation readiness">
        <div className="h-full rounded-full bg-accent transition-all duration-500" style={{ width: `${readiness.score}%` }} />
      </div>
      <span className="text-muted">{readiness.score}% ready · {readiness.decidedHigh} of {readiness.totalHigh} essentials decided</span>
      {readiness.blockers?.length > 0 && (
        <span className="text-unclear" title={readiness.blockers.join('\n')}>· {readiness.blockers.length} blocking</span>
      )}
    </div>
  )
}

function ExportMenu({ srs, onToast }) {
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
    document.addEventListener('mousedown', onDown)
    return () => document.removeEventListener('mousedown', onDown)
  }, [])

  return (
    <details ref={menu} className="relative">
      <summary className="btn-primary !list-none cursor-pointer text-xs [&::-webkit-details-marker]:hidden">
        <Download size={14} /> Export <ChevronDown size={12} aria-hidden="true" />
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

export default function BriefTab({ srs, setSrs, onUndo, canUndo, analysis, onToast, onBack }) {
  const [openOnly, setOpenOnly] = useState(false)

  useEffect(() => {
    const onKey = (event) => {
      const typing = ['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName)
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'z' && !event.shiftKey && !typing && canUndo) {
        event.preventDefault()
        onUndo()
        onToast('Undone')
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [canUndo, onUndo, onToast])

  if (!srs) {
    return (
      <div className="panel flex flex-col items-center justify-center px-6 py-20 text-center">
        <span className="flex h-12 w-12 items-center justify-center rounded-full bg-accentSoft text-accent"><FileText size={22} aria-hidden="true" /></span>
        <p className="mt-4 text-sm text-muted">Your brief has not been written yet.</p>
        <button onClick={onBack} className="btn-ghost mt-5 text-xs"><ArrowLeft size={14} /> Back to the questions</button>
      </div>
    )
  }

  const patchSection = (sectionId, updater) => setSrs((previous) => ({ ...previous, sections: previous.sections.map((section) => (section.id === sectionId ? updater(section) : section)) }))
  const patchItem = (sectionId, itemId, patch) => patchSection(sectionId, (section) => ({ ...section, items: section.items.map((item) => (item.id === itemId ? { ...item, ...patch } : item)) }))
  const removeItem = (sectionId, itemId) => { patchSection(sectionId, (section) => ({ ...section, items: section.items.filter((item) => item.id !== itemId) })); onToast('Row removed. Ctrl+Z to undo') }

  const addItem = (sectionId) => {
    patchSection(sectionId, (section) => {
      const used = new Set(srs.sections.flatMap((entry) => entry.items.map((item) => item.id)))
      let n = 1
      while (used.has(`USR-${String(n).padStart(3, '0')}`)) n += 1
      return { ...section, items: [...section.items, { id: `USR-${String(n).padStart(3, '0')}`, text: 'New requirement - click to edit', source: MANUAL, priority: 'medium', criteria: ['Client confirms on review.'], evidence: null }] }
    })
  }

  const confirmItem = (sectionId, item) => patchItem(sectionId, item.id, { source: MANUAL, text: stripTbc(item.text), criteria: ['Client confirms on review.'] })
  const updateChecklist = (itemId, text) => setSrs((previous) => ({ ...previous, checklist: previous.checklist.map((item) => (item.id === itemId ? { ...item, text } : item)) }))
  const toggleChecklist = (itemId) => setSrs((previous) => ({ ...previous, checklist: previous.checklist.map((item) => (item.id === itemId ? { ...item, done: !item.done } : item)) }))
  const updateQuestion = (index, text) => setSrs((previous) => ({ ...previous, clientQuestions: previous.clientQuestions.map((question, position) => (position === index ? text : question)) }))

  const allItems = srs.sections.flatMap((section) => section.items || [])
  const sourced = allItems.filter((item) => item.source === 'Original request' || item.source === 'Client answer').length
  const pending = allItems.filter((item) => isOpen(item) && !item.id.startsWith('OQ-')).length
  const meta = srs.meta || {}
  const visibleSections = (srs.sections || []).filter((section) => !openOnly || section.items.some(isOpen))

  return (
    <div>
      <div className="no-print mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <button onClick={onBack} className="btn-ghost !py-2 text-xs"><ArrowLeft size={13} /> Questions</button>
          <span className="hidden text-xs text-muted sm:inline">{sourced} sourced · {pending} to confirm</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-line/80 bg-paper/70 px-3 py-1.5 text-xs text-muted">
            <input type="checkbox" checked={openOnly} onChange={(event) => setOpenOnly(event.target.checked)} className="h-3.5 w-3.5 accent-accent" />
            Open items only
          </label>
          <button onClick={() => { onUndo(); onToast('Undone') }} disabled={!canUndo} className="btn-ghost !rounded-full !p-2.5 disabled:opacity-30" title="Undo last edit (Ctrl+Z)" aria-label="Undo last edit"><Undo2 size={14} /></button>
          <ExportMenu srs={srs} onToast={onToast} />
        </div>
      </div>

      <details className="no-print mb-4 lg:hidden">
        <summary className="flex cursor-pointer list-none items-center justify-between rounded-xl border border-line/80 bg-paper/70 px-4 py-2.5 text-xs font-medium text-ink [&::-webkit-details-marker]:hidden">
          Jump to a section <ChevronDown size={14} aria-hidden="true" />
        </summary>
        <div className="mt-2 grid grid-cols-2 gap-1 rounded-xl border border-line/70 bg-paper/60 p-2">
          {(srs.sections || []).map((section) => (
            <a key={section.id} href={`#sec-${section.id}`} className="rounded-lg px-2 py-1.5 text-[11px] text-ink/80 transition hover:bg-cream">
              <span className="mr-1 font-mono text-[10px] text-muted">{section.id}</span>{SECTION_LABELS[section.id]}
            </a>
          ))}
        </div>
      </details>

      <div className="sheet overflow-hidden">
        <header className="print-cover border-b border-line/70 px-6 pb-9 pt-9 sm:px-12 sm:pb-11 sm:pt-12">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="inline-flex items-center gap-2 text-xs font-semibold text-accent"><FileText size={14} aria-hidden="true" /> Requirements brief</span>
            <span className="text-[11px] text-muted">Draft for review</span>
          </div>
          <EditableText as="h1" value={srs.title} onCommit={(value) => setSrs((previous) => ({ ...previous, title: value }))} className="mt-4 max-w-3xl font-serif text-[34px] leading-[1.08] text-ink sm:text-[52px]" />
          <EditableText value={srs.subtitle} multiline onCommit={(value) => setSrs((previous) => ({ ...previous, subtitle: value }))} className="mt-3 block max-w-2xl text-[16px] leading-relaxed text-ink/70" />
          <div className="mt-6 flex flex-wrap items-center gap-2">
            <span className="pill capitalize">{analysis?.category || meta.category || 'project'}</span>
            <span className="pill">{srs.source === 'ai' ? 'AI draft, checked' : 'Guided draft'}</span>
            <span className="pill">v{meta.version || '0.1'} · {meta.status || 'Draft'}</span>
            <span className="pill">{meta.date || new Date().toISOString().slice(0, 10)}</span>
          </div>
        </header>

        <div className="border-b border-line/70 bg-cream/60 px-6 py-4 sm:px-12">
          <ReadinessStrip readiness={srs.readiness} />
        </div>

        <div className="brief-grid grid gap-10 px-6 py-9 sm:px-12 sm:py-11 lg:grid-cols-[minmax(0,1fr)_220px]">
          <div className="min-w-0 space-y-11">
            {visibleSections.length === 0 && (
              <p className="rounded-2xl border border-dashed border-line px-4 py-10 text-center text-sm text-muted">
                Nothing is left to confirm. Untick &ldquo;Open items only&rdquo; to see the full brief.
              </p>
            )}

            {visibleSections.map((section) => {
              const questionsSection = section.id === '15'
              const rows = questionsSection ? [] : openOnly ? section.items.filter(isOpen) : section.items
              return (
                <section key={section.id} id={`sec-${section.id}`} className="scroll-mt-24">
                  <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                    <span className="flex h-7 w-7 items-center justify-center rounded-full bg-accentSoft font-mono text-[11px] font-medium text-accent">{section.id}</span>
                    <h2 className="font-serif text-[26px] leading-tight text-ink sm:text-[28px]">{SECTION_LABELS[section.id] || section.heading}</h2>
                  </div>

                  {(section.paragraphs || []).some((paragraph) => paragraph?.trim()) && (
                    <div className="mt-3 space-y-1.5">
                      {(section.paragraphs || []).map((paragraph, index) => (
                        <EditableText
                          key={index}
                          value={paragraph}
                          multiline
                          onCommit={(value) => patchSection(section.id, (current) => ({ ...current, paragraphs: current.paragraphs.map((entry, position) => (position === index ? value : entry)) }))}
                          className="block max-w-2xl text-[15.5px] leading-7 text-ink/85"
                        />
                      ))}
                    </div>
                  )}

                  {questionsSection && (
                    <p className="mt-3 max-w-2xl text-[15px] leading-relaxed text-ink/80">
                      These are collected in <a href="#client-questions" className="font-medium text-accent underline-offset-4 hover:underline">Questions for the client</a> at the end of the brief.
                    </p>
                  )}

                  {rows.length > 0 && (
                    <ul className="mt-4 divide-y divide-line/70 border-t border-line/70">
                      {rows.map((item) => (
                        <li key={item.id} className="grid gap-2 py-4 md:grid-cols-[minmax(0,1fr)_150px] md:gap-6">
                          <div className="flex gap-3">
                            <span className="mt-0.5 w-14 shrink-0 font-mono text-[11px] text-muted/80">{item.id}</span>
                            <div className="min-w-0">
                              <EditableText value={item.text} multiline onCommit={(value) => patchItem(section.id, item.id, { text: value })} className="block text-[15.5px] leading-7 text-ink" />
                              {item.evidence && (
                                <p className="mt-1.5 max-w-xl text-[13px] italic leading-relaxed text-ink/60">
                                  {isOpen(item) || item.source === MANUAL ? 'Why we ask: ' : 'From: '}{item.evidence}
                                </p>
                              )}
                              {(item.criteria || []).length > 0 && (
                                <p className="mt-1 max-w-xl text-[13px] leading-relaxed text-ink/60">
                                  <span className="font-medium text-ink/60">Done when</span> {(item.criteria || []).join(' ')}
                                </p>
                              )}
                            </div>
                          </div>
                          <div className="flex items-start gap-3 pl-[68px] md:flex-col md:items-end md:gap-1.5 md:pl-0">
                            <SourceTag source={item.source} />
                            <PriorityDot priority={item.priority} withLabel />
                            <div className="no-print ml-auto flex items-center gap-1 md:ml-0">
                              {isOpen(item) && section.id !== '15' && (
                                <button onClick={() => confirmItem(section.id, item)} aria-label={`Mark ${item.id} as settled`} title="Mark as settled" className="rounded-full p-1.5 text-muted/70 transition hover:bg-confirmed/10 hover:text-confirmed"><Check size={13} /></button>
                              )}
                              <button onClick={() => removeItem(section.id, item.id)} aria-label={`Remove ${item.id}`} title="Remove this row" className="rounded-full p-1.5 text-muted/50 transition hover:bg-missing/10 hover:text-missing"><X size={13} /></button>
                            </div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}

                  {section.id === '12' && <TimelineChart timeline={srs.timeline} />}

                  {section.id !== '1' && section.id !== '15' && !openOnly && (
                    <button onClick={() => addItem(section.id)} className="no-print mt-3 inline-flex items-center gap-1.5 text-xs font-medium text-muted transition hover:text-accent"><Plus size={13} /> Add a line</button>
                  )}
                </section>
              )
            })}

            {srs.checklist?.length > 0 && (
              <section className="avoid-break border-t border-line/70 pt-8">
                <div className="flex items-center gap-2">
                  <ListChecks size={17} className="text-accent" aria-hidden="true" />
                  <h2 className="font-serif text-[24px] text-ink">Deliverables checklist</h2>
                </div>
                <div className="mt-3 space-y-2">
                  {srs.checklist.map((item) => (
                    <label key={item.id} className="flex items-start gap-2.5 text-[15px] leading-snug">
                      <input type="checkbox" checked={Boolean(item.done)} onChange={() => toggleChecklist(item.id)} className="mt-0.5 h-4 w-4 shrink-0 accent-accent" />
                      <span className={item.done ? 'text-muted line-through' : 'text-ink'}>
                        <EditableText as="span" value={item.text} onCommit={(value) => updateChecklist(item.id, value)} />
                      </span>
                    </label>
                  ))}
                </div>
              </section>
            )}

            {srs.clientQuestions?.length > 0 && (
              <section id="client-questions" className="avoid-break scroll-mt-24 border-t border-line/70 pt-8">
                <div className="flex items-center gap-2">
                  <Mail size={16} className="text-unclear" aria-hidden="true" />
                  <h2 className="font-serif text-[24px] text-ink">Questions for the client</h2>
                </div>
                <ol className="mt-3 space-y-2.5">
                  {srs.clientQuestions.map((question, index) => (
                    <li key={index} className="flex gap-3 text-[15px] leading-relaxed">
                      <span className="mt-0.5 font-mono text-[11px] text-muted">{String(index + 1).padStart(2, '0')}</span>
                      <EditableText as="span" value={question} multiline onCommit={(value) => updateQuestion(index, value)} className="min-w-0 text-ink" />
                    </li>
                  ))}
                </ol>
              </section>
            )}

            {meta.revisions?.length > 0 && !openOnly && (
              <section className="avoid-break border-t border-line/70 pt-8">
                <h2 className="font-serif text-[24px] text-ink">Revision history</h2>
                <div className="mt-3 space-y-2 text-xs">
                  {meta.revisions.map((revision) => (
                    <div key={revision.version} className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                      <span className="font-mono text-[11px] text-muted">v{revision.version}</span>
                      <span className="text-muted">{revision.date}</span>
                      <span className="text-ink">{revision.note}</span>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </div>

          <aside className="no-print hidden lg:block">
            <div className="sticky top-24 rounded-2xl border border-line/70 bg-cream/40 p-4">
              <div className="eyebrow px-1">On this page</div>
              <ul className="mt-2.5 space-y-0.5">
                {(srs.sections || []).map((section) => {
                  const open = section.items.filter(isOpen).length
                  return (
                    <li key={section.id}>
                      <a href={`#sec-${section.id}`} className="flex items-center justify-between gap-2 rounded-lg px-2 py-1.5 text-xs text-ink/80 transition hover:bg-paper hover:text-ink">
                        <span className="leading-snug"><span className="mr-1.5 font-mono text-[10px] text-muted">{section.id}</span>{SECTION_LABELS[section.id]}</span>
                        {open > 0 && section.id !== '15' && <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-unclear" title={`${open} open`} />}
                      </a>
                    </li>
                  )
                })}
              </ul>
            </div>
          </aside>
        </div>

        <footer className="border-t border-line/70 px-6 py-4 text-[11px] text-muted sm:px-12">
          BriefReady · Confirmed facts are sourced; everything else is marked to be confirmed.
        </footer>
      </div>
    </div>
  )
}
