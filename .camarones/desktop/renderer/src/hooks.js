import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { follow } from './cmd.js'
import { peek } from './server.js'
import { currentTheme } from './theme.js'

// The address after the #, as state: the app routes by it.
export function useHash() {
  const [hash, setHash] = useState(typeof location !== 'undefined' ? location.hash : '')
  useEffect(() => {
    const on = () => setHash(location.hash)
    addEventListener('hashchange', on)
    return () => removeEventListener('hashchange', on)
  }, [])
  return hash
}

// The theme the window resolved (the picked one, else the system's) as state, for what a library draws on its own.
export function useTheme() {
  const [theme, setTheme] = useState(() => (typeof window !== 'undefined' ? currentTheme() : 'light'))
  useEffect(() => {
    const query = matchMedia('(prefers-color-scheme: dark)')
    const on = () => setTheme(currentTheme())
    query.addEventListener('change', on)
    return () => query.removeEventListener('change', on)
  }, [])
  return theme
}

// A store with get() and subscribe(fn) (jobs.js) as React state; the same snapshot when rendered to text (tests).
export const useStore = (store) => useSyncExternalStore(store.subscribe, store.get, store.get)

// The agent CLIs installed on this machine (GET app/agents) and the one picked: the last one used, by default.
export function useAgents(srv) {
  const pick = (a) => (a?.agents.some((x) => x.id === a.last) ? a.last : a?.agents[0]?.id || '')
  const [seen] = useState(() => peek(srv, 'app/agents'))
  const [agents, setAgents] = useState(seen?.agents ?? null)
  const [agent, setAgent] = useState(pick(seen))
  useEffect(() => {
    srv.get('app/agents').then((a) => {
      setAgents(a.agents)
      setAgent((cur) => (cur === pick(seen) ? pick(a) : cur))        // one picked meanwhile stays
    }, () => setAgents((cur) => cur ?? []))
  }, [])
  const label = (id) => agents?.find((a) => a.id === id)?.label || id
  return { agents, agent, setAgent, label }
}

// A job of the server started by `start` (a POST that answers with the job), followed to its end: run() resolves to
// the finished job (status, rc, result, stopped, lines), so a panel can read a --json result or chain the next step. The
// window's jobs store looks at once, so the panel below shows it. `known` is the result to show while it runs.
export function useJob(srv, jobs, start, known = () => undefined) {
  const [job, setJob] = useState(null)              // {status, lines[], rc, result, stopped}
  const [error, setError] = useState('')
  const alive = useRef(true)
  useEffect(() => {                                 // set again on a remount (dev StrictMode unmounts and remounts once)
    alive.current = true
    return () => { alive.current = false }
  }, [])
  async function run(...args) {
    setError('')
    setJob({ status: 'running', lines: [], result: known(...args) })
    const lines = []
    try {
      const started = await start(...args)
      if (alive.current) setJob((j) => ({ ...j, id: started.id }))
      jobs?.refresh()
      const end = await follow(srv, started, { gone: () => !alive.current,
        onLine: (l) => { lines.push(l); if (alive.current) setJob((j) => ({ ...j, lines: [...j.lines, l] })) } })
      if (end && alive.current) setJob((j) => ({ ...j, status: end.status, rc: end.rc, result: end.result, stopped: end.stopped }))
      jobs?.refresh()
      return end && { ...end, lines }
    } catch (e) {
      if (alive.current) { setError(e.message); setJob(null) }
      return null
    }
  }
  const stop = () => job?.id && srv.post(`app/jobs/${job.id}/cancel`, {}).catch((e) => setError(e.message))
  return { job, error, run, stop, running: job?.status === 'running' }
}

// A catalog command (POST app/cmd, lib/appapi.py); a quiet one (a panel's background read) stays out of the jobs panel,
// and one that answers in --json shows its last result while it reads again: each is a process of its own.
export function useCmd(srv, jobs, { quiet = false } = {}) {
  const key = (cmd, args) => (quiet && args?.json ? `cmd ${cmd} ${JSON.stringify(args)}` : null)
  const c = useJob(srv, jobs, (cmd, args = {}, confirmed = false) => srv.post('app/cmd', { cmd, args, confirmed, quiet }),
    (cmd, args) => (key(cmd, args) && srv.last?.peek(key(cmd, args))) || undefined)
  const run = async (cmd, args, confirmed) => {
    const end = await c.run(cmd, args, confirmed)
    if (end?.status === 'done' && end.result && key(cmd, args)) srv.last?.keep(key(cmd, args), end.result)
    return end
  }
  return { ...c, run }
}

// A Kit dev task (POST app/kitdev, lib/kitdev.py): the bench of a checkout of the kit.
export const useKit = (srv, jobs) => useJob(srv, jobs, (task, body = {}) => srv.post('app/kitdev', { task, ...body }))
