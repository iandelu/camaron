import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test } from 'vitest'
import { jobsStore } from './jobs.js'
import Board from './sections/Board.jsx'
import Decisions from './sections/Decisions.jsx'
import Interviews from './sections/Interviews.jsx'
import Libs from './sections/Libs.jsx'
import Plan from './sections/Plan.jsx'
import Quality from './sections/Quality.jsx'
import RepoCards from './sections/RepoCards.jsx'
import RepoPage from './sections/RepoPage.jsx'
import Settings from './sections/Settings.jsx'
import SonarView from './sections/SonarView.jsx'
import Summary from './sections/Summary.jsx'
import TeamStrip, { Repo } from './sections/TeamStrip.jsx'

// Every change of section mounts the screen anew. The first paint (what rendering to text gives: no effect has run) has
// to come from the last answers, or the whole app goes blank and back on every click.
const first = (View, answers = {}, props = {}) => {
  const asked = []
  const srv = { get: () => new Promise(() => {}), post: () => new Promise(() => {}),
    peek: (name) => { asked.push(name); return answers[name] ?? null } }
  const html = renderToStaticMarkup(<View srv={srv} jobs={jobsStore(srv.get)} app={{}} {...props} />)
  return { html, asked }
}

test.each([
  ['Summary', Summary, ['app/summary', 'sync', 'app/onboard/state', 'app/agents']],
  ['RepoCards', RepoCards, ['app/repos']],
  ['RepoPage', RepoPage, ['app/repo'], { name: 'api' }],
  ['Quality', Quality, ['health', 'app/info']],
  ['Libs', Libs, ['inventory']],
  ['SonarView', SonarView, ['health']],
  ['TeamStrip', TeamStrip, ['sync']],
  ['the team repo', Repo, ['sync']],
  ['Decisions', Decisions, ['app/adr', 'app/adr/candidates']],
  ['Board', Board, ['kanban']],
  ['Plan', Plan, ['pipeline']],
  ['Settings', Settings, ['app/machine']],
  ['Interviews', Interviews, ['interview', 'pipeline']],
])('%s starts from its last answers', (_, View, names, props) => {
  expect(first(View, {}, props).asked).toEqual(expect.arrayContaining(names))
})

test('a screen with a last answer draws it at once; without one it waits as before', () => {
  const inv = { libraries: [{ ecosystem: 'npm', name: 'left-pad', versions: ['1.3.0'], repos: ['api'] }], at: '2026-12-18T10:00:00' }
  expect(first(Libs).html).toContain('cu-skel')
  const { html } = first(Libs, { inventory: inv })
  expect(html).not.toContain('cu-skel')
  expect(html).toContain('left-pad')
})

test('the team repo card, on every Docs tab, keeps its address and its state', () => {
  const { html } = first(Repo, { sync: { remote: 'git@host:team/cam-docs.git', branch: 'main', ahead: 2, behind: 0, dirty: [] } })
  expect(html).not.toContain('cu-skel')
  expect(html).toContain('value="git@host:team/cam-docs.git"')
})
