import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'

const css = readFileSync(new URL('./tailwind.css', import.meta.url), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '')

test('the cascade order is fixed in one statement', () => {
  expect(css).toMatch(/@layer theme, vendor, legacy, base, components, utilities;/)
})
test('no global preflight while legacy CSS exists', () => {
  expect(css).not.toMatch(/preflight/)
  expect(css).not.toMatch(/@import\s+["']tailwindcss["']/)
})
test('the reset reaches only the kit parts', () => {
  expect(css).toMatch(/@layer base\s*\{[\s\S]*:where\(\[data-slot\]\)/)
})
test('both apps and the kit are scanned for classes', () => {
  for (const tree of ['./', '../../desktop/renderer/src', '../../portal/app/src'])
    expect(css).toContain(`@source "${tree}"`)
})
test('nothing animates for who asked for less motion', () => {
  expect(css).toMatch(/@media \(prefers-reduced-motion: reduce\)\s*\{[^}]*\[data-slot\][^}]*animation:\s*none/)
})
test('nothing is fetched from another host', () => {
  expect(css).not.toMatch(/https?:\/\//)
})
test('only the theme\'s colours exist as utilities', () => {
  expect(css).toMatch(/@theme\s*\{[^}]*--color-\*:\s*initial/)
})
