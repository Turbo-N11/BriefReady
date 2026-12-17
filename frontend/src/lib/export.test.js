import test from 'node:test'
import assert from 'node:assert/strict'
import { toMarkdown } from './export.js'

function sampleSrs() {
  return {
    title: 'Sample brief',
    meta: { category: 'website', version: '0.1', status: 'Draft', date: '2026-12-17' },
    sections: [{
      id: '1',
      heading: 'Introduction',
      paragraphs: ['A sample project.'],
      items: [],
    }],
    checklist: [],
    clientQuestions: [],
    estimate: {
      disclaimer: 'Indicative planning estimate.',
      method: 'Function Point Analysis (IFPUG-style)',
      tdi: 42,
      currency: 'INR',
      functionPoints: {
        unadjusted: 12,
        vaf: 1.07,
        adjusted: 12.84,
        components: [{ type: 'ILF', name: 'Pages and content records', complexity: 'average', weight: 10, basis: '4 pages in scope' }],
        drivers: [{ type: 'ILF', name: 'Pages and content records', weight: 10, count: 1, share: 83.3 }],
      },
      effort: { low: 92.4, likely: 115.6, high: 150.2 },
      duration: { low: 3.1, likely: 3.9, high: 5, teamSize: 1, hoursPerWeek: 30 },
      cost: { low: 166000, likely: 208000, high: 270000, contingency: 0.2, currency: 'INR' },
      confidence: { level: 'medium', score: 75, note: 'Some decisions are open.' },
      budget: { message: 'Likely estimate is within budget.' },
      schedule: { message: 'Fits the 6-week plan.' },
      fit: {
        budget: { status: 'over', ceiling: 150000, affordableHours: 90, currentHours: 115.6, scopeReductionPct: 22.1, gapAmount: 58000, message: 'Over.' },
        schedule: { status: 'tight', plannedWeeks: 6, currentWeeks: 3.9, requiredWeeklyHours: 19.3, availableWeeklyHours: 30, currentTeamSize: 1, suggestedTeamSize: 1, gapWeeks: 0, message: 'Tight.' },
      },
      assumptions: ['Blended rate: Rs 700 per hour.'],
      exclusions: ['Taxes and third-party fees.'],
    },
    riskManagement: {
      summary: '1 risk identified: 0 critical, 0 high, 1 medium, 0 low. Top risk: Scope | creep (score 6).',
      strategy: { mitigation: 'Keep scope signed off.', monitoring: 'Track change requests.', management: 'Review weekly.' },
      reviewCadence: 'Weekly',
      register: [{
        id: 'R-001',
        title: 'Scope | creep',
        description: 'Extra requests arrive late.',
        probability: 2,
        impact: 3,
        score: 6,
        level: 'medium',
        mitigation: 'Use a change log.',
        monitoring: { metric: 'Change requests', cadence: 'Weekly', threshold: 'More than one' },
        contingency: 'Rebaseline the plan.',
        owner: 'Project lead',
        status: 'Open',
      }],
      assumptions: ['Scores use probability x impact from 1 to 5.'],
    },
  }
}

test('toMarkdown returns empty output without an SRS', () => {
  assert.equal(toMarkdown(null), '')
})

test('toMarkdown includes estimate, top cost drivers and assumptions', () => {
  const markdown = toMarkdown(sampleSrs())
  assert.match(markdown, /## Cost estimate \(Function Points\)/)
  assert.match(markdown, /### Top cost drivers/)
  assert.match(markdown, /\| ILF \| Pages and content records \| 10 \| 83\.3% \|/)
  assert.match(markdown, /### Function-point breakdown/)
  assert.match(markdown, /### Estimate assumptions/)
  assert.match(markdown, /### Estimate exclusions/)
  assert.match(markdown, /₹2,08,000/)
  assert.match(markdown, /\| Budget fit \| Over - 90 h affordable vs 115\.6 h estimated; 22\.1% scope cut needed; ₹58,000 over \|/)
  assert.match(markdown, /\| Schedule fit \| Tight - 19\.3 h\/wk needed vs 30 h\/wk available; team 1 -> 1 \|/)
})

test('toMarkdown includes the RMMM register and escapes table pipes', () => {
  const markdown = toMarkdown(sampleSrs())
  assert.match(markdown, /## Risk management \(RMMM\)/)
  assert.match(markdown, /Scope \\\| creep/)
  assert.match(markdown, /Change requests; Weekly; threshold: More than one/)
  assert.match(markdown, /### RMMM assumptions/)
  assert.match(markdown, /Use a change log\./)
})

test('toMarkdown omits feature sections when estimate and risk data are absent', () => {
  const srs = sampleSrs()
  delete srs.estimate
  delete srs.riskManagement
  const markdown = toMarkdown(srs)
  assert.doesNotMatch(markdown, /Cost estimate \(Function Points\)/)
  assert.doesNotMatch(markdown, /Risk management \(RMMM\)/)
  assert.match(markdown, /## Introduction/)
})
