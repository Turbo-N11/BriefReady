export const RISK_LEVELS = {
  critical: {
    label: 'Critical',
    badge: 'border-missing/40 bg-missing/15 text-missing',
    cell: 'bg-missing/20 text-missing',
    dot: 'bg-missing',
  },
  high: {
    label: 'High',
    badge: 'border-missing/25 bg-missing/[0.08] text-missing',
    cell: 'bg-missing/10 text-missing',
    dot: 'bg-missing/80',
  },
  medium: {
    label: 'Medium',
    badge: 'border-unclear/25 bg-unclear/[0.08] text-unclear',
    cell: 'bg-unclear/10 text-unclear',
    dot: 'bg-unclear',
  },
  low: {
    label: 'Low',
    badge: 'border-confirmed/25 bg-confirmed/[0.07] text-confirmed',
    cell: 'bg-confirmed/10 text-confirmed',
    dot: 'bg-confirmed',
  },
  none: {
    label: 'No active risks',
    badge: 'border-line bg-cream/60 text-muted',
    cell: 'bg-line/30 text-muted',
    dot: 'bg-muted/50',
  },
}

export const RISK_ORDER = ['critical', 'high', 'medium', 'low']
export const RISK_STATUSES = ['Open', 'Mitigating', 'Accepted', 'Closed']

export const PROBABILITY_LABELS = {
  1: 'Rare',
  2: 'Unlikely',
  3: 'Possible',
  4: 'Likely',
  5: 'Almost certain',
}

export const IMPACT_LABELS = {
  1: 'Negligible',
  2: 'Minor',
  3: 'Moderate',
  4: 'Major',
  5: 'Severe',
}

const clampScore = (value) => Math.max(1, Math.min(5, Math.round(Number(value) || 3)))

export function riskLevel(score) {
  if (score >= 15) return 'critical'
  if (score >= 10) return 'high'
  if (score >= 5) return 'medium'
  return 'low'
}

export function normalizeRisk(risk) {
  const probability = clampScore(risk.probability)
  const impact = clampScore(risk.impact)
  const score = probability * impact
  return {
    ...risk,
    probability,
    impact,
    score,
    level: riskLevel(score),
    status: risk.status || 'Open',
    monitoring: {
      metric: risk.monitoring?.metric || '',
      cadence: risk.monitoring?.cadence || '',
      threshold: risk.monitoring?.threshold || '',
    },
    basis: Array.isArray(risk.basis) ? risk.basis.filter(Boolean) : [],
  }
}

export function withRegister(management, register) {
  const normalized = register.map(normalizeRisk)
  const active = normalized.filter((risk) => risk.status !== 'Closed')
  const counts = { critical: 0, high: 0, medium: 0, low: 0 }
  const activeCounts = { critical: 0, high: 0, medium: 0, low: 0 }
  normalized.forEach((risk) => { counts[risk.level] += 1 })
  active.forEach((risk) => { activeCounts[risk.level] += 1 })
  const top = active.reduce((best, risk) => (!best || risk.score > best.score ? risk : best), null)
  const overallScore = top ? top.score : 0
  const overallLevel = active.length ? riskLevel(overallScore) : 'none'
  const closedCount = normalized.length - active.length
  const riskWord = normalized.length === 1 ? 'risk' : 'risks'
  const summary = !normalized.length
    ? 'No risks in the register.'
    : closedCount > 0
      ? `${normalized.length} ${riskWord} tracked · ${closedCount} closed. Active exposure: ${activeCounts.critical} critical, ${activeCounts.high} high, ${activeCounts.medium} medium, ${activeCounts.low} low. Top active risk: ${top ? `${top.title} (score ${overallScore})` : 'None'}.`
      : `${normalized.length} ${riskWord} identified: ${counts.critical} critical, ${counts.high} high, ${counts.medium} medium, ${counts.low} low. Top risk: ${top ? `${top.title} (score ${overallScore})` : 'None'}.`
  return {
    ...management,
    register: normalized,
    counts,
    activeCounts,
    active,
    closedCount,
    overallScore,
    overallLevel,
    total: normalized.length,
    identified: Math.max(management.identified || 0, normalized.length),
    summary,
  }
}

export function updateRisk(management, id, patch) {
  const register = (management.register || []).map((risk) => {
    if (risk.id !== id) return risk
    const next = { ...risk, ...patch }
    if (patch.monitoring) next.monitoring = { ...risk.monitoring, ...patch.monitoring }
    return next
  })
  return withRegister(management, register)
}

export function removeRisk(management, id) {
  return withRegister(management, (management.register || []).filter((risk) => risk.id !== id))
}

export function createRisk(management) {
  const register = management.register || []
  const highest = register.reduce((best, risk) => {
    const number = Number(String(risk.id || '').replace(/\D/g, '')) || 0
    return Math.max(best, number)
  }, 0)
  const next = normalizeRisk({
    id: `R-${String(highest + 1).padStart(3, '0')}`,
    category: 'Custom',
    title: 'New risk - click to edit',
    description: 'Describe what could go wrong and why it matters.',
    probability: 3,
    impact: 3,
    trigger: 'Define the event that signals this risk is materialising.',
    mitigation: 'Define the action that reduces likelihood or impact.',
    monitoring: {
      metric: 'Define the metric to watch',
      cadence: 'Weekly',
      threshold: 'Define the threshold that triggers action',
    },
    contingency: 'Define the fallback if the risk occurs.',
    owner: 'Project lead',
    status: 'Open',
    basis: [],
  })
  return withRegister(management, [...register, next])
}
