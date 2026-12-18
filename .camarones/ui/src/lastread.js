// The last answer of each read a screen looks at (peek): opened again, the screen shows it at once and asks again behind
// it, instead of starting blank. What nobody looked at is not kept (a job's polls). An answer equal to the one kept
// comes back as that same object, so React has nothing to draw again.
export function lastReads() {
  const kept = new Map()
  return {
    peek(key) {
      if (!kept.has(key)) kept.set(key, null)
      return kept.get(key)
    },
    keep(key, answer) {
      if (!kept.has(key)) return answer
      const was = kept.get(key)
      if (was === null || JSON.stringify(was) !== JSON.stringify(answer)) kept.set(key, answer)
      return kept.get(key)
    },
    forget() { kept.forEach((_, key) => kept.set(key, null)) },      // a write: what was read before may no longer be so
  }
}
