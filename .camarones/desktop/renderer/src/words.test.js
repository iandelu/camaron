// Long keys of this app (to refresh words.json): from desktop/renderer, a throwaway test file that runs
//   console.log(JSON.stringify(longKeys(S), null, 2))
// with longKeys from '@camaron/ui/words.js' and S from './i18n.js', via `npx vitest run <file>`.
import { test, expect } from 'vitest'
import { longKeys, audit, KINDS } from '@camaron/ui/words.js'
import { S } from './i18n.js'
import words from './words.json'

test('every string of eight words or more is listed, given a kind, or shortened', () => {
  const r = audit({ long: longKeys(S), legacy: words.legacy, kinds: words.kinds })
  expect(r, `shorten the string, or give its key a kind in words.json (${KINDS.join(', ')})`).toEqual({ unlisted: [], stale: [], badKinds: [] })
})
// Equal, not at most: a ceiling left above the list would let the list grow back unseen.
test('the legacy list can only shrink', () => {
  expect(words.legacy.length, 'lower ceiling in words.json in the commit that shortens the list').toBe(words.ceiling)
})
