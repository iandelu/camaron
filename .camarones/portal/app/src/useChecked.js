import { useEffect, useRef, useState } from 'react'
import { STATIC } from './api.js'
import { docsGet, peekDocs } from './docsApi.js'

const QUICK = { check: 0 }

// A read without its check keeps the last check known (null: none yet).
export const withCheck = (x, was) => ({ ...x, check: x.check ?? was?.check ?? null })

// A read that also runs the project's check (`check`), which reads every repo: half a minute on a big project. The view
// shows its last answer, then the read without the check, then the whole one. An older load never lands on a newer one.
export function useChecked(name) {
  const turn = useRef(0)
  const [s, setS] = useState(() => {
    const last = peekDocs(name, QUICK)
    const whole = peekDocs(name)
    return last ? withCheck(last, whole) : whole
  })
  const [error, setError] = useState('')
  const load = async () => {
    const mine = ++turn.current
    try {
      for (const query of STATIC ? [{}] : [QUICK, {}]) {
        const x = await docsGet(name, query)
        if (mine !== turn.current) return
        setS((was) => withCheck(x, was))
        setError('')
      }
    } catch (e) { if (mine === turn.current) setError(e.message) }
  }
  useEffect(() => { load(); return () => { turn.current++ } }, [])
  return { s, error, load }
}
