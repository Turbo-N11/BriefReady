async function getJSON(path, options = {}) {
  const response = await fetch(path, options)
  let data = null
  try {
    data = await response.json()
  } catch {
    data = null
  }
  if (!response.ok) {
    throw new Error(data?.error || `Request failed with status ${response.status}`)
  }
  return data
}

function post(path, body) {
  return getJSON(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const getHealth = () => getJSON('/api/health')
export const getCategories = () => getJSON('/api/categories')
export const analyzeRequest = (request, category) => post('/api/analyze', { request, category })
export const buildSRS = (request, category, analysis, answers, requestAnswers) => post('/api/srs', { request, category, analysis, answers, requestAnswers })
export const estimateProject = (request, category, analysis, answers, requestAnswers, assumptions) => post('/api/estimate', { request, category, analysis, answers, requestAnswers, assumptions })

export async function exportDocx(srs) {
  const response = await fetch('/api/export/docx', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(srs) })
  if (!response.ok) {
    let message = `Export failed with status ${response.status}`
    try { message = (await response.json()).error || message } catch { /* not JSON */ }
    throw new Error(message)
  }
  return response.blob()
}
