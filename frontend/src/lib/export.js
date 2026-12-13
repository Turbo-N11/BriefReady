import { SECTION_LABELS, SOURCE_LABELS } from './labels.js'

const cell = (value) => String(value ?? '').replace(/\|/g, '\\|').replace(/\n+/g, ' ').trim()
const slug = (value) => String(value || '').toLowerCase().replace(/[^a-z0-9\s-]/g, '').trim().replace(/\s+/g, '-')
const titleCase = (value) => String(value || '').replace(/\b\w/g, (letter) => letter.toUpperCase())
const weekRange = (phase) => {
  const from = Math.floor(phase.start + 1)
  const to = Math.max(from, Math.ceil(phase.start + phase.weeks))
  return from === to ? `Wk ${from}` : `Wk ${from}\u2013${to}`
}

export function toMarkdown(srs) {
  if (!srs) return ''
  const meta = srs.meta || {}
  const sections = srs.sections || []
  const items = sections.flatMap((section) => section.items || [])
  const sourced = items.filter((item) => item.source === 'Original request' || item.source === 'Client answer').length
  const pending = items.filter((item) => item.source === 'To be confirmed').length
  const category = titleCase(meta.category || 'project')
  const date = meta.date || new Date().toISOString().slice(0, 10)

  const lines = [`# ${srs.title}`, '']
  if (srs.subtitle) lines.push(srs.subtitle, '')
  lines.push(`**Version** ${cell(meta.version || '0.1')} · **Status** ${cell(meta.status || 'Draft')} · **Date** ${cell(date)}`, '')
  lines.push(`*${category}${srs.readiness ? ` · ${srs.readiness.score}% ready (${srs.readiness.decidedHigh} of ${srs.readiness.totalHigh} essentials decided)` : ''}*`, '')
  lines.push('---', '')

  if (sections.length) {
    lines.push('## Contents', '')
    sections.forEach((section) => {
      const heading = section.heading || SECTION_LABELS[section.id] || section.id
      lines.push(`- [${cell(heading)}](#${slug(heading)})`)
    })
    lines.push('')
  }

  lines.push('## Document control', '', '| Field | Detail |', '| --- | --- |')
  lines.push(`| Version | ${cell(meta.version || '0.1')} |`)
  lines.push(`| Status | ${cell(meta.status || 'Draft')} |`)
  lines.push(`| Date | ${cell(date)} |`)
  lines.push(`| Category | ${cell(category)} |`)
  lines.push(`| Prepared by | BriefReady |`)
  if (srs.readiness) lines.push(`| Estimation readiness | ${srs.readiness.score}% (${srs.readiness.decidedHigh} of ${srs.readiness.totalHigh} essentials decided) |`)
  lines.push('')

  lines.push('## At a glance', '')
  lines.push(`**Sourced items:** ${sourced} · **To be confirmed:** ${pending}`, '')
  if (srs.readiness?.blockers?.length) {
    lines.push('**Blocking decisions**', '')
    srs.readiness.blockers.forEach((blocker) => lines.push(`- ${cell(blocker)}`))
    lines.push('')
  }
  lines.push('> Confirmed facts are sourced. Everything unresolved is marked To be confirmed, never guessed.', '')

  for (const section of sections) {
    const heading = section.heading || SECTION_LABELS[section.id] || section.id
    lines.push(`## ${cell(heading)}`, '')
    for (const paragraph of section.paragraphs || []) {
      if (paragraph?.trim()) lines.push(paragraph.trim(), '')
    }
    if (section.items?.length && section.id !== '15') {
      lines.push('| Ref | Requirement | Source | Priority | Done when |', '| --- | --- | --- | --- | --- |')
      for (const item of section.items) {
        const requirement = cell(item.text) + (item.evidence ? `<br>_Evidence: ${cell(item.evidence)}_` : '')
        const criteria = (item.criteria || []).map(cell).join('; ') || '-'
        lines.push(`| ${cell(item.id)} | ${requirement} | ${cell(SOURCE_LABELS[item.source] || item.source)} | ${cell(titleCase(item.priority))} | ${criteria} |`)
      }
      lines.push('')
    }
    if (section.id === '12' && srs.timeline?.phases?.length) {
      const timeline = srs.timeline
      lines.push(`**Indicative ${timeline.total}-week plan${timeline.deadlineLabel ? ` to ${timeline.deadlineLabel}` : ''}**`, '')
      lines.push('| Phase | Weeks | Duration |', '| --- | --- | --- |')
      for (const phase of timeline.phases) {
        lines.push(`| ${cell(phase.name)} | ${weekRange(phase)} | ${phase.weeks} wk |`)
      }
      lines.push('')
      for (const assumption of timeline.assumptions || []) lines.push(`- ${cell(assumption)}`)
      if (timeline.assumptions?.length) lines.push('')
    }
  }

  if (srs.checklist?.length) {
    lines.push('## Deliverables checklist', '')
    for (const item of srs.checklist) lines.push(`- [${item.done ? 'x' : ' '}] ${cell(item.text)} (${cell(SOURCE_LABELS[item.source] || item.source)})`)
    lines.push('')
  }

  if (srs.clientQuestions?.length) {
    lines.push('## Questions for the client', '')
    srs.clientQuestions.forEach((question, index) => lines.push(`${index + 1}. ${cell(question)}`))
    lines.push('')
  }

  if (meta.revisions?.length) {
    lines.push('## Revision history', '', '| Version | Date | Note |', '| --- | --- | --- |')
    meta.revisions.forEach((revision) => lines.push(`| ${cell(revision.version)} | ${cell(revision.date)} | ${cell(revision.note)} |`))
    lines.push('')
  }

  lines.push('---', '', '_Generated by BriefReady from the original request and the answers given._', '')
  return lines.join('\n')
}

export async function copyToClipboard(text) {
  if (navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(text)
    return
  }
  const element = document.createElement('textarea')
  element.value = text
  element.style.position = 'fixed'
  element.style.opacity = '0'
  document.body.appendChild(element)
  element.select()
  document.execCommand('copy')
  document.body.removeChild(element)
}

function download(text, filename, type) {
  const blob = new Blob([text], { type })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export const downloadMarkdown = (text, filename) => download(text, filename, 'text/markdown;charset=utf-8')
export const downloadJSON = (value, filename) => download(JSON.stringify(value, null, 2), filename, 'application/json;charset=utf-8')

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export function mailtoQuestions(srs, subject = 'A few questions before we start') {
  const questions = (srs?.clientQuestions || []).map((question, index) => `${index + 1}. ${question}`).join('\n')
  const body = `Hi,\n\nThanks for your message. Before I can give you a reliable estimate, could you answer these?\n\n${questions}\n\nThanks!`
  return `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`
}
