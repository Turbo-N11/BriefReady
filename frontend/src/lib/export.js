import { SECTION_LABELS, SOURCE_LABELS } from './labels.js'

const cell = (value) => String(value ?? '').replace(/\|/g, '\\|').replace(/\n+/g, ' ').trim()
const slug = (value) => String(value || '').toLowerCase().replace(/[^a-z0-9\s-]/g, '').trim().replace(/\s+/g, '-')
const titleCase = (value) => String(value || '').replace(/\b\w/g, (letter) => letter.toUpperCase())
const weekRange = (phase) => {
  const from = Math.floor(phase.start + 1)
  const to = Math.max(from, Math.ceil(phase.start + phase.weeks))
  return from === to ? `Wk ${from}` : `Wk ${from}\u2013${to}`
}
const inr = (value) => `₹${Number(value || 0).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
const num = (value) => Number(value || 0).toLocaleString('en-IN', { maximumFractionDigits: 1 })
const FIT_STATUS = {
  fits: 'Fits', tight: 'Tight', over: 'Over budget', not_stated: 'Not stated', no_ceiling: 'No ceiling',
  conflict: 'Conflicting ceilings', unparsed: 'Not understood', no_baseline: 'No baseline',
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

  if (srs.estimate) {
    const estimate = srs.estimate
    const fp = estimate.functionPoints || {}
    const effort = estimate.effort || {}
    const duration = estimate.duration || {}
    const cost = estimate.cost || {}
    const confidence = estimate.confidence || {}
    lines.push('## Cost estimate (Function Points)', '')
    lines.push(`*${cell(estimate.disclaimer || 'Indicative planning estimate.')}*`, '')
    lines.push('| Metric | Estimate |', '| --- | --- |')
    lines.push(`| Method | ${cell(estimate.method)} |`)
    lines.push(`| Unadjusted function points (UFP) | ${cell(fp.unadjusted)} |`)
    lines.push(`| Value adjustment factor (VAF) | ${cell(fp.vaf)} (TDI ${cell(estimate.tdi)}) |`)
    lines.push(`| Adjusted function points (AFP) | ${cell(fp.adjusted)} |`)
    lines.push(`| Effort (likely) | ${cell(effort.likely)} h (range ${cell(effort.low)}-${cell(effort.high)} h) |`)
    lines.push(`| Duration (likely) | ${cell(duration.likely)} weeks (range ${cell(duration.low)}-${cell(duration.high)} weeks) |`)
    lines.push(`| Cost (range) | ${inr(cost.low)} - ${inr(cost.high)} (${cell(cost.currency || 'INR')}) |`)
    lines.push(`| Cost (likely) | ${inr(cost.likely)} incl. ${Math.round((cost.contingency || 0) * 100)}% contingency |`)
    lines.push(`| Confidence | ${cell(titleCase(confidence.level))} (readiness ${cell(confidence.score)}%) - ${cell(confidence.note)} |`)
    lines.push(`| Budget check | ${cell(estimate.budget?.message)} |`)
    lines.push(`| Schedule check | ${cell(estimate.schedule?.message)} |`)
    const fit = estimate.fit || {}
    if (fit.budget) {
      const status = fit.budget.status === 'over' ? 'Over' : (FIT_STATUS[fit.budget.status] || fit.budget.status)
      const parts = []
      if (fit.budget.ceiling) parts.push(`${num(fit.budget.affordableHours)} h affordable vs ${num(fit.budget.currentHours)} h estimated`)
      if (fit.budget.scopeReductionPct) parts.push(`${num(fit.budget.scopeReductionPct)}% scope cut needed`)
      if (fit.budget.gapAmount) parts.push(`${inr(fit.budget.gapAmount)} over`)
      lines.push(`| Budget fit | ${cell(status)}${parts.length ? ` - ${cell(parts.join('; '))}` : ''} |`)
    }
    if (fit.schedule) {
      const parts = []
      if (fit.schedule.plannedWeeks) {
        parts.push(`${num(fit.schedule.requiredWeeklyHours)} h/wk needed vs ${num(fit.schedule.availableWeeklyHours)} h/wk available`)
        parts.push(`team ${num(fit.schedule.currentTeamSize)} -> ${num(fit.schedule.suggestedTeamSize)}`)
      }
      if (fit.schedule.gapWeeks) parts.push(`${num(fit.schedule.gapWeeks)} weeks over`)
      lines.push(`| Schedule fit | ${cell(FIT_STATUS[fit.schedule.status] || fit.schedule.status)}${parts.length ? ` - ${cell(parts.join('; '))}` : ''} |`)
    }
    lines.push('')

    if (fp.drivers?.length) {
      lines.push('### Top cost drivers', '', '| Type | Component | Weight | Share of UFP |', '| --- | --- | --- | --- |')
      fp.drivers.forEach((driver) => lines.push(`| ${cell(driver.type)} | ${cell(driver.name)} | ${cell(driver.weight)} | ${cell(driver.share)}% |`))
      lines.push('')
    }
    if (fp.components?.length) {
      lines.push('### Function-point breakdown', '', '| Type | Component | Complexity | Weight | Basis |', '| --- | --- | --- | --- | --- |')
      fp.components.forEach((component) => lines.push(`| ${cell(component.type)} | ${cell(component.name)} | ${cell(titleCase(component.complexity))} | ${cell(component.weight)} | ${cell(component.basis)} |`))
      lines.push('')
    }
    if (estimate.assumptions?.length) {
      lines.push('### Estimate assumptions', '')
      estimate.assumptions.forEach((assumption) => lines.push(`- ${cell(assumption)}`))
      lines.push('')
    }
    if (estimate.exclusions?.length) {
      lines.push('### Estimate exclusions', '')
      estimate.exclusions.forEach((exclusion) => lines.push(`- ${cell(exclusion)}`))
      lines.push('')
    }
  }

  if (srs.riskManagement) {
    const management = srs.riskManagement
    lines.push('## Risk management (RMMM)', '')
    lines.push(cell(management.summary), '')
    if (management.strategy) {
      lines.push(`**Mitigation:** ${cell(management.strategy.mitigation)}`, '')
      lines.push(`**Monitoring:** ${cell(management.strategy.monitoring)}`, '')
      lines.push(`**Management:** ${cell(management.strategy.management)}`, '')
    }
    if (management.reviewCadence) lines.push(`_Review cadence: ${cell(management.reviewCadence)}_`, '')
    if (management.register?.length) {
      lines.push('| Ref | Risk | P x I = Score | Level | Mitigation | Monitoring | Contingency | Owner | Status |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |')
      management.register.forEach((risk) => {
        const monitoring = risk.monitoring || {}
        const monitorText = `${monitoring.metric || ''}; ${monitoring.cadence || ''}; threshold: ${monitoring.threshold || ''}`
        lines.push(`| ${cell(risk.id)} | ${cell(risk.title)} — ${cell(risk.description)} | ${cell(risk.probability)} x ${cell(risk.impact)} = ${cell(risk.score)} | ${cell(titleCase(risk.level))} | ${cell(risk.mitigation)} | ${cell(monitorText)} | ${cell(risk.contingency)} | ${cell(risk.owner)} | ${cell(risk.status)} |`)
      })
      lines.push('')
    }
    if (management.assumptions?.length) {
      lines.push('### RMMM assumptions', '')
      management.assumptions.forEach((assumption) => lines.push(`- ${cell(assumption)}`))
      lines.push('')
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
