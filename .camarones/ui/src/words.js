export const KINDS = ['hint', 'empty', 'error', 'decision', 'tour', 'guide', 'chat', 'status', 'aria']

const words = text => text.replace(/\{[^}]*\}/g, 'x').split(/\s+/).filter(Boolean).length

export function longKeys(dict, min = 8) {
  const keys = new Set()
  for (const lang of Object.values(dict))
    for (const [key, text] of Object.entries(lang))
      if (typeof text === 'string' && words(text) >= min) keys.add(key)
  return [...keys].sort()
}

export function audit({ long, legacy, kinds }) {
  const isLong = new Set(long)
  const listed = new Set([...legacy, ...Object.keys(kinds)])
  return {
    unlisted: long.filter(k => !listed.has(k)).sort(),
    stale: [...legacy, ...Object.keys(kinds)].filter(k => !isLong.has(k)).sort(),
    badKinds: Object.keys(kinds).filter(k => !KINDS.includes(kinds[k])).sort(),
  }
}
