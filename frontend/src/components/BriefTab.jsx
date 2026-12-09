import { ArrowLeft, ClipboardCopy, Download, FileCheck2, ListChecks, Send } from 'lucide-react'
import { SECTION_LABELS } from '../lib/labels.js'
import { copyToClipboard, downloadMarkdown, toMarkdown } from '../lib/export.js'
import { EditableText, PriorityDot, SourceBadge } from './ui.jsx'

export default function BriefTab({ srs, setSrs, analysis, onToast, onBack }) {
  if (!srs) {
    return (
      <div className="panel flex flex-col items-center justify-center px-6 py-20 text-center">
        <FileCheck2 size={28} className="text-accent" />
        <p className="mt-4 text-sm text-muted">Your brief hasn't been written yet.</p>
        <button onClick={onBack} className="btn-ghost mt-5 text-xs"><ArrowLeft size={14} /> Back to questions</button>
      </div>
    )
  }

  const patchSection = (sectionId, updater) => {
    setSrs((previous) => ({ ...previous, sections: previous.sections.map((section) => (section.id === sectionId ? updater(section) : section)) }))
  }

  const updateItem = (sectionId, itemId, text) => {
    patchSection(sectionId, (section) => ({ ...section, items: section.items.map((item) => (item.id === itemId ? { ...item, text } : item)) }))
  }

  const updateChecklist = (itemId, text) => {
    setSrs((previous) => ({ ...previous, checklist: previous.checklist.map((item) => (item.id === itemId ? { ...item, text } : item)) }))
  }

  const toggleChecklist = (itemId) => {
    setSrs((previous) => ({ ...previous, checklist: previous.checklist.map((item) => (item.id === itemId ? { ...item, done: !item.done } : item)) }))
  }

  const updateQuestion = (index, text) => {
    setSrs((previous) => ({ ...previous, clientQuestions: previous.clientQuestions.map((question, position) => (position === index ? text : question)) }))
  }

  const copyMarkdown = async () => {
    try {
      await copyToClipboard(toMarkdown(srs))
      onToast('Brief copied as Markdown')
    } catch {
      onToast('Copy failed — check browser permissions')
    }
  }

  const copyQuestions = async () => {
    try {
      const text = srs.clientQuestions.map((question, index) => `${index + 1}. ${question}`).join('\n')
      await copyToClipboard(text)
      onToast('Questions copied')
    } catch {
      onToast('Copy failed — check browser permissions')
    }
  }

  const allItems = srs.sections.flatMap((section) => section.items || [])
  const confirmed = new Set(allItems.filter((item) => item.source !== 'To be confirmed').map((item) => item.text)).size
  const pending = new Set(allItems.filter((item) => item.source === 'To be confirmed').map((item) => item.text)).size

  return (
    <div>
      <div className="no-print mb-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="chip !border-accent/25 !bg-accentSoft !text-accent"><FileCheck2 size={12} /> Ready to edit and send</span>
          <span className="chip">{confirmed} sourced</span>
          <span className="chip !border-unclear/25 !bg-unclear/[0.08] !text-unclear">{pending} to confirm</span>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={onBack} className="btn-ghost !py-2 text-xs"><ArrowLeft size={13} /> Questions</button>
          <button onClick={copyQuestions} className="btn-ghost !py-2 text-xs"><Send size={13} /> Copy questions</button>
          <button onClick={copyMarkdown} className="btn-ghost !py-2 text-xs"><ClipboardCopy size={13} /> Copy brief</button>
          <button onClick={() => { downloadMarkdown(toMarkdown(srs), 'briefready-project-brief.md'); onToast('Brief downloaded') }} className="btn-primary !py-2 text-xs"><Download size={13} /> Download .md</button>
        </div>
      </div>

      <div className="paper overflow-hidden">
        <div className="border-b border-line bg-cream/60 px-7 py-8 sm:px-12">
          <div className="font-mono text-[10px] font-medium uppercase tracking-[0.22em] text-accent">Project brief · software requirements specification</div>
          <EditableText
            as="h1"
            value={srs.title}
            onCommit={(value) => setSrs((previous) => ({ ...previous, title: value }))}
            className="mt-3 font-serif text-3xl font-semibold tracking-tight text-ink sm:text-4xl"
          />
          <EditableText
            value={srs.subtitle}
            multiline
            onCommit={(value) => setSrs((previous) => ({ ...previous, subtitle: value }))}
            className="mt-2 max-w-3xl text-[13px] leading-relaxed text-muted"
          />
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-paper px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-muted ring-1 ring-line">{analysis?.category || 'project'}</span>
            <span className="rounded-full bg-paper px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-muted ring-1 ring-line">{srs.source === 'ai' ? 'Grok 4.7 draft' : 'Guided draft'}</span>
            <span className="rounded-full bg-paper px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-muted ring-1 ring-line">{new Date().toLocaleDateString()}</span>
          </div>
        </div>

        <div className="grid gap-9 px-7 py-8 sm:px-12 lg:grid-cols-[minmax(0,1fr)_260px]">
          <div className="min-w-0 space-y-9">
            {(srs.sections || []).map((section) => (
              <section key={section.id}>
                <div className="flex items-baseline justify-between gap-3 border-b border-line pb-2">
                  <h2 className="font-serif text-lg font-semibold text-ink">{SECTION_LABELS[section.id] || section.heading}</h2>
                  <span className="hidden font-mono text-[9px] uppercase tracking-wider text-muted/70 sm:block">{section.heading}</span>
                </div>
                <div className="mt-3 space-y-2">
                  {(section.paragraphs || []).map((paragraph, index) => (
                    <EditableText
                      key={index}
                      value={paragraph}
                      multiline
                      onCommit={(value) => patchSection(section.id, (current) => ({ ...current, paragraphs: current.paragraphs.map((entry, position) => (position === index ? value : entry)) }))}
                      className="text-[12.5px] leading-relaxed text-muted"
                    />
                  ))}
                </div>
                {section.items?.length > 0 && (
                  <div className="mt-3 overflow-x-auto rounded-lg border border-line">
                    <table className="w-full min-w-[620px] border-collapse text-left text-[11px]">
                      <thead className="bg-cream/70 text-[9px] uppercase tracking-wider text-muted">
                        <tr>
                          <th className="px-3 py-2 font-semibold">Ref</th>
                          <th className="px-3 py-2 font-semibold">Detail</th>
                          <th className="px-3 py-2 font-semibold">From</th>
                          <th className="px-3 py-2 font-semibold">Pri</th>
                          <th className="px-3 py-2 font-semibold">How we'll check</th>
                        </tr>
                      </thead>
                      <tbody>
                        {section.items.map((item) => (
                          <tr key={item.id} className="border-t border-line/70 align-top">
                            <td className="whitespace-nowrap px-3 py-2 font-mono text-[10px] text-muted">{item.id}</td>
                            <td className="min-w-[210px] px-3 py-2 text-ink/85"><EditableText value={item.text} multiline onCommit={(value) => updateItem(section.id, item.id, value)} /></td>
                            <td className="px-3 py-2"><SourceBadge source={item.source} /></td>
                            <td className="px-3 py-2"><PriorityDot priority={item.priority} /></td>
                            <td className="min-w-[170px] px-3 py-2 leading-relaxed text-muted">{(item.criteria || []).join(' · ') || '—'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            ))}
          </div>

          <aside className="space-y-5">
            <div className="rounded-xl border border-line bg-cream/60 p-4">
              <div className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-muted"><ListChecks size={13} className="text-accent" /> Deliverables checklist</div>
              <div className="mt-3 space-y-2.5">
                {(srs.checklist || []).map((item) => (
                  <label key={item.id} className="flex items-start gap-2 text-[11px] leading-snug">
                    <input type="checkbox" checked={Boolean(item.done)} onChange={() => toggleChecklist(item.id)} className="mt-0.5 h-3.5 w-3.5 shrink-0 accent-accent" />
                    <span className={item.done ? 'text-muted line-through' : 'text-ink/85'}>
                      <EditableText as="span" value={item.text} onCommit={(value) => updateChecklist(item.id, value)} className="!text-[11px]" />
                    </span>
                  </label>
                ))}
                {!srs.checklist?.length && <p className="text-[11px] text-muted">No confirmed deliverables to check off yet.</p>}
              </div>
            </div>

            <div className="rounded-xl border border-unclear/25 bg-unclear/[0.06] p-4">
              <div className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-unclear"><Send size={13} /> Questions to send</div>
              <ol className="mt-3 space-y-2">
                {(srs.clientQuestions || []).map((question, index) => (
                  <li key={index} className="flex gap-2 text-[11px] leading-relaxed text-ink/80">
                    <span className="font-mono text-[10px] text-unclear">{index + 1}.</span>
                    <EditableText as="span" value={question} multiline onCommit={(value) => updateQuestion(index, value)} className="!text-[11px]" />
                  </li>
                ))}
                {!srs.clientQuestions?.length && <li className="text-[11px] text-muted">No open questions.</li>}
              </ol>
            </div>

            <div className="rounded-xl border border-line p-4">
              <div className="text-[10px] font-bold uppercase tracking-wider text-muted">A note on assumptions</div>
              <p className="mt-2 text-[11px] leading-relaxed text-muted">A detail is a fact only when it came from <span className="font-semibold text-confirmed">your request</span> or <span className="font-semibold text-accent">your answer</span>. Everything else stays to be confirmed.</p>
            </div>
          </aside>
        </div>

        <footer className="border-t border-line bg-cream/60 px-7 py-5 font-mono text-[10px] uppercase tracking-wider text-muted sm:px-12">
          BriefReady · written from one short request · unsettled details are never treated as facts
        </footer>
      </div>
    </div>
  )
}
