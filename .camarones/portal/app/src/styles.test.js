import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from 'vitest'
import { classesByLayer } from '@camaron/ui/csslayers.js'

// The views take every colour from the theme (.camarones/ui/theme/tokens.css): a raw colour here would skip the dark
// theme and the contrast guard of ui/theme/tokens.test.js.
const read = (rel) => readFileSync(new URL(rel, import.meta.url), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '')

test.each(['./portal.css', './styles.css', './shell/shell.css', './views/views.css'])('%s defines no raw colours', (rel) => {
  expect(read(rel).match(/#[0-9a-f]{3,8}\b|rgba?\(\s*\d/gi) ?? []).toEqual([])
})

// WCAG 2.4.7: a rule that drops the outline gives the focus another visible mark (a border or a shadow) itself.
test.each(['./portal.css', './styles.css', './shell/shell.css', './views/views.css'])('%s never hides the focus', (rel) => {
  for (const [, sel, body] of read(rel).matchAll(/([^{}]+)\{([^}]*outline:\s*(?:none|0)\b[^}]*)\}/g)) {
    expect(sel, sel.trim()).toMatch(/:focus/)
    expect(body, sel.trim()).toMatch(/box-shadow|border/)
  }
})

// WCAG 2.5.8: the portal's own small and icon buttons, the tree's section titles and the audience switch are 24 px
// targets or more (links inside a sentence are exempt).
test('small and icon buttons are 24 px targets', () => {
  const css = read('./portal.css')
  for (const sel of ['button.small', 'button.icon', '.side .group-title', '.audience button']) {
    const body = css.match(new RegExp(`(?:^|\\n)${sel.replace(/\./g, '\\.')}[^{]*\\{([^}]*)\\}`))[1]
    expect(parseFloat((body.match(/min-height:\s*([\d.]+)rem/) || [0, 0])[1]) * 16, sel).toBeGreaterThanOrEqual(24)
  }
})

// WCAG 2.4.11: the sticky header never covers what an anchor or the keyboard scrolls to.
test('the sticky header leaves room above a scrolled-to target', () => {
  expect(read('./portal.css')).toMatch(/html\s*\{[^}]*scroll-padding-top:\s*calc\(var\(--top\)/)
})

test('legacy variables alias the theme in one place', () => {
  const css = read('./portal.css')
  for (const v of ['--bg', '--raise', '--ink', '--ink-3', '--line', '--strong', '--on-strong', '--ok', '--warn', '--danger'])
    expect(css).toMatch(new RegExp(`${v}:\\s*var\\(--`))
  expect(css).not.toMatch(/prefers-color-scheme/)          // theming lives in theme/tokens.css only
})

// --muted, --accent and --on-accent are shadcn's names, set by the theme; an unlayered theme variable would beat a
// legacy one of the same name, so the portal keeps its aliases under other names.
test.each(['./portal.css', './styles.css', './shell/shell.css', './views/views.css'])('%s uses no shadcn-named alias', (rel) => {
  expect(read(rel)).not.toMatch(/--(muted|accent|on-accent)\s*:|var\(--(muted|accent|on-accent)\)|--color-(on-)?accent\b/)
})

test('page links in the KPIs lists and tables are 24 px targets', () => {
  expect(read('./styles.css')).toMatch(/#native \.kpi-table td a, #native a\.more,\s*#native ul\.plain li > a\s*\{[^}]*min-height:\s*1\.5rem/)
})

// WCAG 2.4.7 / 4.1.2: React Flow makes every edge focusable, with no ring and nothing to do; the nodes keep the focus
// (and Enter or Space on one opens its drawer like a click).
test('the pipeline graph does not stop the keyboard on its edges', () => {
  const src = readFileSync(new URL('./Pipeline.jsx', import.meta.url), 'utf-8')
  expect(src).toContain('edgesFocusable={false}')
  expect(src).toMatch(/closest\?\.\('\.react-flow__node'\)[\s\S]{0,80}e\.key === 'Enter' \|\| e\.key === ' '/)
  expect(read('./styles.css')).toMatch(/#native \.react-flow__node:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--color-acento-texto\)/)
})

// A disabled button does nothing, so it never looks like it would: no hover, no press. A pending one (aria-busy, the
// AI thinking) is at full strength with a progress cursor: the shimmer on its label is the feedback.
test('a disabled or pending button never lights up on hover nor presses in', () => {
  const css = read('./portal.css')
  const rules = [...css.matchAll(/(?:^|\n)([^{}\n]*button[^{}\n]*:(?:hover|active)[^{}\n]*)\{/g)].map((m) => m[1])
  expect(rules.length).toBeGreaterThan(1)
  for (const sel of rules)
    for (const part of sel.split(/,(?![^(]*\))/).filter((x) => /^\s*button\b/.test(x)))
      expect(part, part).toContain(':not(:disabled, [aria-disabled="true"])')
  expect(css).toMatch(/button:disabled, button\[aria-disabled="true"\]\s*\{[^}]*opacity:\s*\.5/)
  expect(css).toMatch(/button\[aria-busy="true"\]\s*\{[^}]*opacity:\s*1[^}]*cursor:\s*progress/)
})

// Tailwind's layers: index.css is the one stylesheet main.jsx imports; the legacy sheets sit in their own layer, in
// the order the browser got them before (the shell's and the views' first, as Shell.jsx was imported before main's).
test('index.css imports the Tailwind sheet first and every legacy sheet in the legacy layer', () => {
  const imports = [...readFileSync(new URL('./index.css', import.meta.url), 'utf-8').matchAll(/@import\s+"([^"]+)"([^;]*);/g)]
    .map((m) => [m[1], m[2].trim()])
  expect(imports[0][0]).toMatch(/tailwind\.css$/)
  expect(imports.slice(1)).toEqual([[expect.stringMatching(/ui\.css$/), 'layer(legacy)'], ['./shell/shell.css', 'layer(legacy)'],
    ['./views/views.css', 'layer(legacy)'], ['./portal.css', 'layer(legacy)'], ['./styles.css', 'layer(legacy)']])
})
// Tailwind scans this app's root by itself; a word only a test names must not become a utility of the build.
test('index.css keeps the portal\'s test files out of the class scan', () => {
  expect(readFileSync(new URL('./index.css', import.meta.url), 'utf-8')).toContain('@source not "./**/*.test.*";')
})
test('the pipeline\'s vendor wrapper is one import in the legacy layer', () => {
  expect(readFileSync(new URL('./pipeline-vendor.css', import.meta.url), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '').trim())
    .toMatch(/^@import "[^"]+\.css" layer\(legacy\);$/)
})
test('no module imports a stylesheet but index.css and the vendor wrapper', () => {
  const walk = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)])
  const root = fileURLToPath(new URL('.', import.meta.url))
  for (const file of walk(root).filter((f) => /\.jsx?$/.test(f) && !/\.test\.jsx?$/.test(f)))
    for (const [, spec] of readFileSync(file, 'utf-8').matchAll(/import\s+['"]([^'"]+\.css)['"]/g))
      expect(spec, file).toMatch(/^\.\/index\.css$|-vendor\.css$/)
})

// Keyframe names are global: Tailwind's theme and tw-animate-css define these, and an unlayered one beats a legacy one.
test('no legacy keyframes carry a name Tailwind defines', () => {
  const taken = ['spin', 'ping', 'pulse', 'bounce', 'enter', 'exit', 'accordion-down', 'accordion-up', 'collapsible-down', 'collapsible-up', 'caret-blink']
  for (const rel of ['./portal.css', './styles.css', './shell/shell.css', './views/views.css']) {
    const css = readFileSync(new URL(rel, import.meta.url), 'utf-8')
    for (const [, name] of css.matchAll(/@keyframes\s+([\w-]+)/g)) expect(taken, `${rel} ${name}`).not.toContain(name)
  }
})

// A class of a legacy sheet that equals a bare-word Tailwind utility is a utility too, and utilities beat the legacy layer.
test('no class of the portal equals a bare-word Tailwind utility', () => {
  const bare = ['absolute', 'relative', 'fixed', 'static', 'sticky', 'block', 'inline', 'flex', 'grid', 'table', 'contents',
    'hidden', 'visible', 'invisible', 'collapse', 'container', 'truncate', 'italic', 'underline', 'uppercase', 'lowercase',
    'capitalize', 'border', 'outline', 'ring', 'shadow', 'blur', 'grayscale', 'invert', 'sepia', 'filter', 'transition',
    'transform', 'resize', 'grow', 'shrink', 'isolate', 'ordinal', 'antialiased', 'paused', 'running']
  const sheets = ['./portal.css', './styles.css', './shell/shell.css', './views/views.css']
  const read = (rel) => readFileSync(new URL(rel, import.meta.url), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '')
  // running: the portal's own class sets no property the utility sets, so nothing of it changes
  const allowed = (rel, c) => rel === './styles.css' && c === 'running'
  const walk = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)])
  const root = fileURLToPath(new URL('.', import.meta.url))
  for (const file of walk(root).filter((f) => /\.jsx$/.test(f) && !/\.test\.jsx$/.test(f)))
    for (const [, value] of readFileSync(file, 'utf-8').matchAll(/className="([^"]*)"/g))
      expect(value.split(/\s+/).filter((c) => bare.includes(c)), file).toEqual([])
  for (const rel of sheets)
    expect([...read(rel).matchAll(/\.([a-z][\w-]*)/g)].map((m) => m[1]).filter((c) => bare.includes(c) && !allowed(rel, c)), rel).toEqual([])
})

// The committed build as the browser gets it (the entry's sheet, then the chunks'), read by cascade layer. CI rebuilds
// it and compares, so what holds here holds for what ships.
const BUILD = fileURLToPath(new URL('../../app-build/assets/', import.meta.url))
const builtCss = readdirSync(BUILD).filter((f) => f.endsWith('.css'))
  .sort((a, b) => Number(b.startsWith('index-')) - Number(a.startsWith('index-')))
  .map((f) => readFileSync(join(BUILD, f), 'utf-8')).join('\n')
const layers = classesByLayer(builtCss)

// A class rule outside every layer would beat them all; it would show here as a layer named ''.
test('the build declares the cascade layers in their order', () => {
  const names = [...layers.keys()]
  expect(names[0] === 'properties' ? names.slice(1) : names).toEqual(['theme', 'legacy', 'base', 'components', 'utilities'])
})

// A utility beats a legacy or vendor class of the same name (xyflow's sheet is legacy too).
const SHARED = [
  // the run pill (.pill.run.running, colour and border only); the utility sets animation-play-state to running, the
  // default, and no portal sheet pauses an animation
  'running',
  'sr-only', // the kit's own rule (ui.css) and the utility say the same
]
test('a utility shares its name with a legacy or vendor class only where it is harmless', () => {
  const legacy = layers.get('legacy')
  expect([...layers.get('utilities')].filter((c) => legacy.has(c)).sort()).toEqual(SHARED)
})

test('the build\'s CSS asks nothing of another host', () => {
  const css = builtCss.replace(/\/\*[\s\S]*?\*\//g, '')
  expect(css.match(/url\(\s*['"]?\s*(?:https?:|\/\/)[^)]*\)/gi) ?? []).toEqual([])
  expect(css.match(/@import\b[^;]*/g) ?? []).toEqual([])
})

// Tailwind scans this app's root and the kit's src, never a test or a stylesheet: a utility no such file names is there
// because a test or the desktop app names it (as shadow and ease-in-out were).
test('every utility of the build is named by a file this app ships', () => {
  const walk = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.name === 'node_modules' ? [] : e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)])
  const roots = ['..', '../../../ui/src'].map((rel) => fileURLToPath(new URL(rel, import.meta.url)))
  const sources = roots.flatMap(walk).filter((f) => !/\.test\.|\.css$|package-lock\.json$/.test(f))
    .map((f) => readFileSync(f, 'utf-8')).join('\n')
  const named = (c) => new RegExp(`(?<![\\w-])${c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\w-])`).test(sources)
  expect([...layers.get('utilities')].filter((c) => !named(c))).toEqual([])
})
