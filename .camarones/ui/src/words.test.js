import { test, expect } from 'vitest'
import { longKeys, audit } from './words.js'

const dict = { es: { a: 'uno dos tres cuatro cinco seis siete ocho', b: 'corto', c: 'x {n} y' },
               en: { a: 'short', b: 'one two three four five six seven eight nine', c: 'x {n} y' } }
test('a key is long when any language has eight words', () => expect(longKeys(dict)).toEqual(['a', 'b']))
test('a placeholder counts as one word', () => expect(longKeys({ es: { p: 'a b c d e f g {muchas palabras aquí}' } })).toEqual(['p']))
test('the audit names what is unlisted, stale or of an unknown kind', () => {
  expect(audit({ long: ['a', 'b', 'c'], legacy: ['a', 'gone'], kinds: { b: 'hint', d: 'tour', c: 'poem' } }))
    .toEqual({ unlisted: [], stale: ['d', 'gone'], badKinds: ['c'] })
})
