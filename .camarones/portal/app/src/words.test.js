// Keys are prefixed by source: `portal:` = src/i18n.js, `docs:` = src/i18n/portal.js, `kit:` = ui/i18n/index.js.
// Long keys (to refresh words.json): from portal/app, a throwaway test file that runs
//   console.log(JSON.stringify(long, null, 2))
// with `long` built as below, via `npx vitest run <file>`.
import { test, expect } from 'vitest'
import { longKeys, audit, KINDS } from '@camaron/ui/words.js'
import { S } from './i18n.js'
import { I18N } from './i18n/portal.js'
import { S as KIT } from '../../../ui/i18n/index.js'
import words from './words.json'

const prefixed = (p, d) => longKeys(d).map(k => `${p}:${k}`)
const long = [...prefixed('portal', S), ...prefixed('docs', I18N), ...prefixed('kit', KIT)]

test('every string of eight words or more is listed, given a kind, or shortened', () => {
  const r = audit({ long, legacy: words.legacy, kinds: words.kinds })
  expect(r, `shorten the string, or give its key a kind in words.json (${KINDS.join(', ')})`).toEqual({ unlisted: [], stale: [], badKinds: [] })
})
// Equal, not at most: a ceiling left above the list would let the list grow back unseen.
test('the legacy list can only shrink', () => {
  expect(words.legacy.length, 'lower ceiling in words.json in the commit that shortens the list').toBe(words.ceiling)
})
