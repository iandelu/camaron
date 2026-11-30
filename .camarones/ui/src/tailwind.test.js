import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'

const raw = readFileSync(new URL('./tailwind.css', import.meta.url), 'utf-8')
const css = raw.replace(/\/\*[\s\S]*?\*\//g, '')

test('the cascade order is fixed in one statement', () => {
  expect(css).toMatch(/@layer theme, legacy, base, components, utilities;/)
})
test('no global preflight while legacy CSS exists', () => {
  expect(css).not.toMatch(/preflight/)
  expect(css).not.toMatch(/@import\s+["']tailwindcss["']/)
})
test('the reset reaches only the kit parts', () => {
  expect(css).toMatch(/@layer base\s*\{[\s\S]*:where\(\[data-slot\]\)/)
})
// Each app's own root is found by Tailwind's automatic detection; a build carries no class only the other app names,
// and no class only a test names (each app's index.css keeps its own tests out).
test('the kit is scanned for classes, the other app is not', () => {
  expect(css).toContain('@source "./";')
  expect(css).not.toMatch(/@source\s+"[^"]*(desktop|portal)/)
})
// Read before comments are stripped: the glob itself holds a "/*".
test('no test file of the kit is scanned', () => {
  expect(raw).toMatch(/^@source not "\.\/\*\*\/\*\.test\.\*";$/m)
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
test('every theme key is mapped to its variable', () => {
  const block = css.match(/@theme inline\s*\{([^}]*)\}/)[1]
  const keys = ['background', 'foreground', 'card', 'card-foreground', 'popover', 'popover-foreground', 'primary',
    'primary-foreground', 'secondary', 'secondary-foreground', 'muted', 'muted-foreground', 'accent', 'accent-foreground',
    'destructive', 'border', 'input', 'ring', 'sidebar', 'sidebar-foreground', 'sidebar-primary',
    'sidebar-primary-foreground', 'sidebar-accent', 'sidebar-accent-foreground', 'sidebar-border', 'sidebar-ring',
    'chart-1', 'chart-2', 'chart-3', 'chart-4', 'chart-5']
  for (const k of keys) expect(block, k).toContain(`--color-${k}: var(--${k});`)
})
