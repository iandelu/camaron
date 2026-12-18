import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, expect, test, vi } from 'vitest'
import { getJSON, peekJSON, postJSON } from './api.js'
import { docsGet, peekDocs } from './docsApi.js'
import { withCheck } from './useChecked.js'
import Ci from './Ci.jsx'
import Data from './Data.jsx'
import Health from './Health.jsx'
import Kanban from './Kanban.jsx'
import Kpis from './Kpis.jsx'
import Libs from './Libs.jsx'
import Stories from './Stories.jsx'
import Sync from './Sync.jsx'
import { DocView } from './views/Doc.jsx'
import Review from './views/Review.jsx'

vi.mock('./core.js', () => ({ core: { t: (k) => k, mode: () => 'live', lang: () => '', tree: () => ({}), hrefFor: (p) => p,
  byPath: () => null, ago: () => '', langName: (l) => l } }))
const answer = (body) => vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, status: 200, json: async () => body })))
afterEach(() => vi.unstubAllGlobals())

// The shell mounts a view anew on every address. Its first paint (what rendering to text gives: no effect has run) comes
// from the last answer, or the portal goes blank and back on every click.
test.each([['Ci', Ci], ['Data', Data], ['Health', Health], ['Kanban', Kanban], ['Kpis', Kpis], ['Libs', Libs],
  ['Stories', Stories], ['Sync', Sync], ['Review', Review]])('%s waits the first time it opens', (_, View) => {
  expect(renderToStaticMarkup(<View />)).toContain('cu-skel')
})

test('a view opened again draws its last answer at once', async () => {
  answer({ libraries: [{ ecosystem: 'npm', name: 'left-pad', versions: ['1.3.0'], repos: ['api'] }], at: '2026-12-18T10:00:00' })
  await getJSON('inventory')
  const libs = renderToStaticMarkup(<Libs />)
  expect(libs).not.toContain('cu-skel')
  expect(libs).toContain('left-pad')
  answer({ snapshot: null })
  await getJSON('health')
  expect(renderToStaticMarkup(<Health />)).not.toContain('cu-skel')
  answer({ queue: [{ path: 'a.md', title: 'Page A', trust: 'draft' }], feedback: [], changes: {}, check: null })
  await docsGet('status', { check: 0 })
  const review = renderToStaticMarkup(<Review />)
  expect(review).toContain('Page A')
  expect(review).toContain('Checking the docs against the code')       // the check is still on its way, and the queue does not wait for it
})

test('both ways to read share what they remember', async () => {
  expect(peekDocs('viewers')).toBeNull()
  answer({ c4: 1 })
  await getJSON('viewers')
  expect(peekDocs('viewers')).toEqual({ c4: 1 })
  expect(peekJSON('viewers')).toBe(peekDocs('viewers'))
})

test('a read without the check keeps the last one known', () => {
  const check = { errors: [], warnings: ['w'] }
  expect(withCheck({ queue: [1], check: null }, { queue: [], check })).toEqual({ queue: [1], check })
  expect(withCheck({ queue: [1], check: null }, null)).toEqual({ queue: [1], check: null })
  expect(withCheck({ queue: [1], check }, { check: { errors: ['old'], warnings: [] } }).check).toBe(check)
})

test('the review shows where its first page comes from without asking again', async () => {
  answer({ queue: [{ path: 'b.md', title: 'Page B', trust: 'draft' }], feedback: [], changes: {}, check: { errors: [], warnings: [] } })
  await docsGet('status', { check: 0 })
  expect(renderToStaticMarkup(<Review />)).toContain('cu-skel')
  answer({ path: 'b.md', sources: ['api/src/Visit.java:L1-L9'] })
  await docsGet('doc', { path: 'b.md' })
  const out = renderToStaticMarkup(<Review />)
  expect(out).not.toContain('cu-skel')
  expect(out).toContain('api/src/Visit.java:L1-L9')
})

test('a page opened again is there at once, and gone from memory after a write', async () => {
  answer({ path: 'c.md', title: 'Page C', exists: true, raw: '# Page C', trust: 'draft', sources: [], blocks: [] })
  expect(renderToStaticMarkup(<DocView path="c.md" order={[]} />)).toContain('cu-skel')
  await docsGet('doc', { path: 'c.md', lang: '', track: 1 })
  const out = renderToStaticMarkup(<DocView path="c.md" order={[]} />)
  expect(out).not.toContain('cu-skel')
  expect(out).toContain('Page C')
  await postJSON('doc', { path: 'c.md', raw: '# Other' })
  expect(renderToStaticMarkup(<DocView path="c.md" order={[]} />)).toContain('cu-skel')
})
