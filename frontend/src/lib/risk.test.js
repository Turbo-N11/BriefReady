import test from 'node:test'
import assert from 'node:assert/strict'
import {
  RISK_LEVELS, createRisk, normalizeRisk, removeRisk, riskLevel, updateRisk, withRegister,
} from './risk.js'

function management() {
  return {
    identified: 3,
    strategy: { mitigation: 'Mitigate', monitoring: 'Monitor', management: 'Manage' },
    reviewCadence: 'Weekly',
    register: [
      {
        id: 'R-001',
        title: 'Critical outage',
        description: 'A launch-blocking outage.',
        category: 'Delivery',
        probability: 5,
        impact: 5,
        status: 'Open',
        monitoring: { metric: 'Uptime', cadence: 'Daily', threshold: 'Below 99%' },
      },
      {
        id: 'R-002',
        title: 'Scope creep',
        description: 'Extra requests arrive late.',
        category: 'Scope',
        probability: 4,
        impact: 3,
        status: 'Mitigating',
      },
      {
        id: 'R-003',
        title: 'Minor wording change',
        description: 'Copy needs a tweak.',
        category: 'Content',
        probability: 1,
        impact: 2,
        status: 'Closed',
      },
    ],
  }
}

test('riskLevel uses the documented score bands', () => {
  assert.equal(riskLevel(1), 'low')
  assert.equal(riskLevel(4), 'low')
  assert.equal(riskLevel(5), 'medium')
  assert.equal(riskLevel(9), 'medium')
  assert.equal(riskLevel(10), 'high')
  assert.equal(riskLevel(14), 'high')
  assert.equal(riskLevel(15), 'critical')
  assert.equal(riskLevel(25), 'critical')
})

test('withRegister computes total counts and active exposure separately', () => {
  const source = management()
  const result = withRegister(source, source.register)
  assert.equal(result.total, 3)
  assert.equal(result.overallScore, 25)
  assert.equal(result.overallLevel, 'critical')
  assert.equal(result.closedCount, 1)
  assert.equal(result.active.length, 2)
  assert.deepEqual(result.counts, { critical: 1, high: 1, medium: 0, low: 1 })
  assert.deepEqual(result.activeCounts, { critical: 1, high: 1, medium: 0, low: 0 })
  assert.match(result.summary, /3 risks tracked · 1 closed/)
  assert.match(result.summary, /Top active risk: Critical outage \(score 25\)/)
})

test('closing the top risk lowers overall exposure but keeps it in the register', () => {
  const result = updateRisk(management(), 'R-001', { status: 'Closed' })
  assert.equal(result.register.length, 3)
  assert.equal(result.register[0].status, 'Closed')
  assert.equal(result.overallScore, 12)
  assert.equal(result.overallLevel, 'high')
  assert.equal(result.activeCounts.critical, 0)
  assert.equal(result.counts.critical, 1)
  assert.match(result.summary, /2 closed/)
  assert.match(result.summary, /Top active risk: Scope creep \(score 12\)/)
})

test('closing every risk clears active exposure', () => {
  let result = updateRisk(management(), 'R-001', { status: 'Closed' })
  result = updateRisk(result, 'R-002', { status: 'Closed' })
  assert.equal(result.active.length, 0)
  assert.equal(result.overallScore, 0)
  assert.equal(result.overallLevel, 'none')
  assert.equal(RISK_LEVELS.none.label, 'No active risks')
  assert.match(result.summary, /Top active risk: None/)
})

test('normalizeRisk clamps scores and fills monitoring defaults', () => {
  const risk = normalizeRisk({ probability: 9, impact: -2, monitoring: { metric: 'Defects' } })
  assert.equal(risk.probability, 5)
  assert.equal(risk.impact, 1)
  assert.equal(risk.score, 5)
  assert.equal(risk.level, 'medium')
  assert.equal(risk.status, 'Open')
  assert.equal(risk.monitoring.metric, 'Defects')
  assert.equal(risk.monitoring.cadence, '')
  assert.equal(risk.monitoring.threshold, '')
  assert.deepEqual(risk.basis, [])
})

test('updateRisk recalculates level and merges monitoring fields', () => {
  const result = updateRisk(management(), 'R-001', { impact: 2, monitoring: { threshold: 'Below 95%' } })
  const updated = result.register.find((risk) => risk.id === 'R-001')
  assert.equal(updated.score, 10)
  assert.equal(updated.level, 'high')
  assert.equal(updated.monitoring.metric, 'Uptime')
  assert.equal(updated.monitoring.cadence, 'Daily')
  assert.equal(updated.monitoring.threshold, 'Below 95%')
  assert.equal(result.overallLevel, 'high')
})

test('createRisk appends the next reference and removeRisk drops it', () => {
  const created = createRisk(management())
  const added = created.register[created.register.length - 1]
  assert.equal(added.id, 'R-004')
  assert.equal(added.title, 'New risk - click to edit')
  assert.equal(added.status, 'Open')
  assert.equal(created.total, 4)

  const removed = removeRisk(created, 'R-004')
  assert.equal(removed.total, 3)
  assert.equal(removed.register.some((risk) => risk.id === 'R-004'), false)
})

test('an empty register reports no risks', () => {
  const result = withRegister(management(), [])
  assert.equal(result.total, 0)
  assert.equal(result.overallLevel, 'none')
  assert.equal(result.summary, 'No risks in the register.')
})
