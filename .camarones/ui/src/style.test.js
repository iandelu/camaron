import { readdirSync, readFileSync } from 'node:fs'
import { expect, test } from 'vitest'

// The kit takes every colour from the theme, draws no emoji (text glyphs only, CAMARON.md) and sizes by svh, never vh.
const dir = new URL('./', import.meta.url)
const files = readdirSync(dir).filter((f) => /\.(css|jsx?)$/.test(f) && !f.includes('.test.'))
const read = (f) => readFileSync(new URL(f, dir), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')

test('there are kit files to check', () => expect(files).toContain('ui.css'))

// tailwind.css maps shadcn's own --color-accent key, which is another thing.
test.each(files.filter((f) => f !== 'tailwind.css'))('%s uses the renamed primary pair, not --color-accent', (f) => {
  expect(read(f)).not.toMatch(/--color-(on-)?accent\b/)
})

test.each(files)('%s has no raw colours', (f) => {
  expect(read(f).match(/#[0-9a-f]{3,8}\b|rgba?\(\s*\d|hsla?\(\s*\d/gi) ?? []).toEqual([])
})

test.each(files)('%s has no emoji', (f) => {
  expect(read(f).match(/\p{Extended_Pictographic}/gu) ?? []).toEqual([])
})

test.each(files)('%s sizes by svh, not vh', (f) => {
  expect(read(f).match(/\d(?:\.\d+)?vh\b/g) ?? []).toEqual([])
})

test('everything interactive shows a focus ring', () => {
  expect(read('ui.css')).toMatch(/:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--color-acento-texto\)/)
})

// WCAG 2.4.7: one ring for every interactive element of both apps, not only the kit's own classes; --color-acento-texto
// reaches 4.5:1 on both canvases (theme/tokens.test.js), well over the 3:1 a focus indicator needs.
test('the focus ring covers links, buttons, fields, folds and anything focusable', () => {
  const rule = read('ui.css').match(/:where\(([^)]*(?:\([^)]*\)[^)]*)*)\):focus-visible\s*\{/)
  expect(rule).not.toBeNull()
  for (const sel of ['a[href]', 'button', 'input', 'select', 'textarea', 'summary', '[tabindex]'])
    expect(rule[1]).toContain(sel)
})

// WCAG 2.5.8: 24 × 24 px at least; the small button is the smallest control, and a trust pill that links is one too.
test.each(['.cu-btn--sm', '.cu-crumbs a', 'a.cu-trust'])('%s is a 24 px target or more', (sel) => {
  const body = read('ui.css').match(new RegExp(`${sel.replace('.', '\\.')}\\s*\\{([^}]*)\\}`))[1]
  expect(parseFloat(body.match(/min-height:\s*([\d.]+)rem/)[1]) * 16).toBeGreaterThanOrEqual(24)
})

// WCAG 2.4.1: a link to skip to the content, first in the page, hidden until it takes the focus.
test('the skip link stays off screen until it is focused', () => {
  const css = read('ui.css')
  expect(css).toMatch(/\.cu-skip\s*\{[^}]*position:\s*absolute/)
  expect(css).toMatch(/\.cu-skip:focus(-visible)?\s*\{[^}]*(top|transform)/)
  expect(css).toMatch(/main\[tabindex="-1"\]:focus\s*\{/)    // and the main it lands on takes the focus quietly
})

// AI at work shimmers like the loading skeleton; for who asked for less motion it is the words, still. Both ends of
// the sweep are text colours that reach 4.5:1 (theme/tokens.test.js), so the word stays legible at every frame.
test('the thinking shimmer moves only without reduced motion, between two legible text colours', () => {
  const css = read('ui.css')
  expect(css).toMatch(/\.cu-thinking\s*\{[^}]*--cu-think-base:\s*var\(--color-ink-dim\)[^}]*--cu-think-glint:\s*var\(--color-ink\)[^}]*color:\s*var\(--cu-think-base\)/)
  const moving = css.match(/@media \(prefers-reduced-motion: no-preference\)\s*\{([\s\S]*?)\n\}/)
  expect(moving).not.toBeNull()
  expect(moving[1]).toMatch(/\.cu-thinking\s*\{[^}]*background-clip:\s*text[^}]*animation:\s*cu-thinking/)
  expect(css.replace(moving[0], '')).not.toMatch(/\.cu-thinking[^{]*\{[^}]*animation/)
  expect(css).toMatch(/\.cu-chip--info \.cu-thinking\s*\{[^}]*--cu-think-base:\s*var\(--color-acento-texto\)/)
})

// A disabled or pending button does nothing, so it never looks like it would: no hover, no press.
test('a disabled or pending kit button does not light up on hover', () => {
  const css = read('ui.css')
  for (const [, sel] of css.matchAll(/(?:^|\n)([^{}\n]*\.cu-btn[^{}\n]*:hover[^{}\n]*)\{/g))
    expect(sel, sel).toContain(':not(:disabled, [aria-disabled="true"])')
  expect(css).toMatch(/\.cu-btn\[aria-disabled="true"\]/)
})

test('chart animations run only without reduced motion and move only transform and opacity', () => {
  const css = read('ui.css')
  const moving = css.match(/@media \(prefers-reduced-motion: no-preference\)\s*\{([\s\S]*?)\n\}/)[1]
  for (const cls of ['cu-bars-bar', 'cu-seg-part', 'cu-hbars-fill', 'cu-spark-line', 'cu-spark-area', 'cu-spark-dot'])
    expect(moving, cls).toMatch(new RegExp(`\\.${cls}[^{]*\\{[^}]*animation:`))
  expect(css.replace(moving, '')).not.toMatch(/\.cu-(bars|seg|hbars|spark)[^{]*\{[^}]*animation/)
  for (const [, body] of css.matchAll(/@keyframes cu-(?:grow-y|grow-x|fade|pop)\s*\{([\s\S]*?\})\s*\}/g))
    for (const [, prop] of body.matchAll(/([\w-]+)\s*:/g)) expect(['transform', 'opacity']).toContain(prop)
})

// The sparkline's viewBox scales with its tile: capped in width, and its strokes never scale, so the marks stay thin.
test('the sparkline keeps thin marks however wide its tile is', () => {
  const css = read('ui.css')
  expect(css).toMatch(/\.cu-spark\s*\{[^}]*max-width:\s*20rem/)
  for (const cls of ['cu-spark-line', 'cu-spark-axis'])
    expect(css, cls).toMatch(new RegExp(`\\.${cls}\\s*\\{[^}]*vector-effect:\\s*non-scaling-stroke`))
})

// Keyframe names are global: Tailwind's theme and tw-animate-css define these, and an unlayered one beats a legacy one.
test('no legacy keyframes carry a name Tailwind defines', () => {
  const taken = ['spin', 'ping', 'pulse', 'bounce', 'enter', 'exit', 'accordion-down', 'accordion-up', 'collapsible-down', 'collapsible-up', 'caret-blink']
  for (const rel of ['./ui.css']) {
    const css = readFileSync(new URL(rel, import.meta.url), 'utf-8')
    for (const [, name] of css.matchAll(/@keyframes\s+([\w-]+)/g)) expect(taken, `${rel} ${name}`).not.toContain(name)
  }
})

// The look of the thirteen components (phase 0 of the redesign): values the apps' own sheets build on.
test.each([
  ['.cu-btn', /min-height:\s*2rem/], ['.cu-btn', /border-radius:\s*var\(--consola-radio-control\)/],
  ['.cu-btn--sm', /min-height:\s*1\.75rem/], ['.cu-card', /border-radius:\s*var\(--consola-radio-tarjeta\)/],
  ['.cu-chip', /border-radius:\s*var\(--consola-radio-chico\)/], ['.cu-input', /min-height:\s*2rem/],
])('%s has its new look', (sel, decl) => {
  const body = read('ui.css').match(new RegExp(`(?:^|\\n)${sel.replace('.', '\\.')}\\s*\\{([^}]*)\\}`))[1]
  expect(body).toMatch(decl)
})

test('a chip is a soft fill with no border', () => {
  const body = read('ui.css').match(/(?:^|\n)\.cu-chip\s*\{([^}]*)\}/)[1]
  expect(body).toMatch(/border:\s*0/)
})

// The scoped reset of tailwind.css reaches [data-slot]; on a component styled by ui.css it would wipe those rules.
test('the thirteen components carry no data-slot', () => {
  expect(read('components.jsx')).not.toContain('data-slot')
})

// shadcn's sources ship dark: and outline-none: every component added to components/ui/ is read, not a list of names.
const shadcn = readdirSync(new URL('components/ui/', dir)).filter((f) => f.endsWith('.jsx') && !f.includes('.test.'))
  .map((f) => `components/ui/${f}`)

test('shadcn\'s components are found where they live', () => expect(shadcn).toContain('components/ui/tooltip.jsx'))

test.each([...shadcn, 'hint.jsx', 'icons.jsx'])('%s takes colours from the theme keys only', (f) => {
  const src = read(f)
  expect(src).not.toMatch(/dark:/)
  expect(src.match(/#[0-9a-f]{3,8}\b|rgba?\(\s*\d|hsla?\(\s*\d|-\[#/gi) ?? []).toEqual([])
  expect(src).not.toMatch(/outline-(none|hidden)/)
})

// A class of a legacy sheet that equals a bare-word utility is a utility too, and utilities beat the legacy layer.
const BARE_UTILITIES = ['absolute', 'relative', 'fixed', 'static', 'sticky', 'block', 'inline', 'flex', 'grid', 'table',
  'contents', 'hidden', 'visible', 'invisible', 'collapse', 'container', 'truncate', 'italic', 'underline', 'uppercase',
  'lowercase', 'capitalize', 'border', 'outline', 'ring', 'shadow', 'blur', 'grayscale', 'invert', 'sepia', 'filter',
  'transition', 'transform', 'resize', 'grow', 'shrink', 'isolate', 'ordinal', 'antialiased', 'paused', 'running']

test('no class of the kit equals a bare-word Tailwind utility', () => {
  const allowed = ['sr-only']    // the kit's own .sr-only and the utility say the same
  const css = read('ui.css')
  const selectors = [...css.matchAll(/\.([a-z][\w-]*)/g)].map((m) => m[1])
  expect(selectors.filter((c) => BARE_UTILITIES.includes(c) && !allowed.includes(c))).toEqual([])
  for (const f of files.filter((n) => n.endsWith('.jsx'))) {
    const tokens = [...read(f).matchAll(/className="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/))
    expect(tokens.filter((c) => BARE_UTILITIES.includes(c)), f).toEqual([])
  }
})
