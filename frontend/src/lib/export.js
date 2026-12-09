import { SECTION_LABELS, SOURCE_LABELS } from './labels.js'

const cell = (value) => String(value ?? '').replace(/\|/g, '\\|').replace(/\n+/g, ' ').trim()

export function toMarkdown(srs) {
  if (!srs) return ''
  const lines = [`# ${srs.title}`, '', srs.subtitle || '', '']
  lines.push('> Confirmed facts are sourced. Unresolved fields are marked To be confirmed.', '')

  for (const section of srs.sections || []) {
    lines.push(`## ${SECTION_LABELS[section.id] || section.heading}`, '')
    for (const paragraph of section.paragraphs || []) {
      if (paragraph?.trim()) lines.push(paragraph.trim(), '')
    }
    if (section.items?.length) {
      lines.push('| ID | Requirement | Source | Priority | Acceptance criteria |', '| --- | --- | --- | --- | --- |')
      for (const item of section.items) {
        lines.push(`| ${cell(item.id)} | ${cell(item.text)} | ${cell(SOURCE_LABELS[item.source] || item.source)} | ${cell(item.priority)} | ${(item.criteria || []).map(cell).join('; ') || '—'} |`)
      }
      lines.push('')
    }
  }

  if (srs.checklist?.length) {
    lines.push('## Deliverables checklist', '')
    for (const item of srs.checklist) {
      lines.push(`- [${item.done ? 'x' : ' '}] ${cell(item.text)} (${cell(SOURCE_LABELS[item.source] || item.source)})`)
    }
    lines.push('')
  }

  if (srs.clientQuestions?.length) {
    lines.push('## Questions for the client', '')
    srs.clientQuestions.forEach((question, index) => lines.push(`${index + 1}. ${cell(question)}`))
    lines.push('')
  }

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

export function downloadMarkdown(text, filename) {
  const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}
