import { readFileSync } from 'node:fs'
import { expect, test } from 'vitest'

// The theme shared by the portal and the desktop app: Cofundo's tokens plus a derived dark theme. Text must stay
// readable in both.
const css = readFileSync(new URL('./tokens.css', import.meta.url), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '')

// The body of the first `{ … }` block that follows `head`, nested blocks included.
function block(text, head) {
  const at = text.indexOf(head)
  if (at < 0) throw new Error(`no block ${head}`)
  const open = text.indexOf('{', at)
  let depth = 0
  for (let i = open; i < text.length; i++) {
    if (text[i] === '{') depth++
    else if (text[i] === '}' && --depth === 0) return text.slice(open + 1, i)
  }
  throw new Error(`unclosed block ${head}`)
}

const declarations = (body) => Object.fromEntries([...body.matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]))

function tokens(theme) {
  const light = declarations(block(css, ':root {'))
  return theme === 'light' ? light : { ...light, ...declarations(block(css, ':root[data-theme="dark"]')) }
}

function rgb(value) {
  const hex = value.match(/^#([0-9a-f]{6})$/i)
  if (!hex) throw new Error(`not a 6-digit hex colour: ${value}`)
  return [0, 2, 4].map((i) => parseInt(hex[1].slice(i, i + 2), 16) / 255)
}

function luminance(value) {
  const [r, g, b] = rgb(value).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

test.each(['light', 'dark'])('text tokens reach 4.5:1 on the canvas (%s)', (theme) => {
  const t = tokens(theme)
  for (const fg of ['--color-ink', '--color-ink-soft', '--color-ink-dim', '--color-acento-texto',
                    '--color-estado-bien', '--color-estado-aviso', '--color-estado-mal'])
    for (const bg of ['--color-canvas', '--color-canvas-elevated', '--color-suave', '--color-lateral'])
      expect(contrast(t[fg], t[bg]), `${fg} on ${bg}`).toBeGreaterThanOrEqual(4.5)
  expect(contrast(t['--color-sobre-primario'], t['--color-primario'])).toBeGreaterThanOrEqual(4.5)
})

// The aurora hero carries small text (eyebrow, notes). Over its strongest stop, mixed over the canvas as app.css does
// (strength 1 light, 0.5 dark), that text uses --color-ink-soft: --color-ink-dim drops to about 3.3:1 there.
const mix = (fg, pct, bg) => '#' + rgb(fg).map((c, i) => Math.round(255 * (c * pct + rgb(bg)[i] * (1 - pct))))
  .map((v) => v.toString(16).padStart(2, '0')).join('')

test.each([['light', 1], ['dark', 0.5]])('small text on the aurora stays readable (%s)', (theme, strength) => {
  const t = tokens(theme)
  for (const [stop, pct] of [['--color-aurora-cyan', 0.58], ['--color-aurora-violet', 0.62], ['--color-aurora-pink', 0.52]]) {
    const bg = mix(t[stop], pct * strength, t['--color-canvas'])
    expect(contrast(t['--color-ink-soft'], bg), `ink-soft on ${stop}`).toBeGreaterThanOrEqual(4.5)
  }
  const app = readFileSync(new URL('../../portal/app/src/portal.css', import.meta.url), 'utf-8')
  expect(app).toMatch(/\.aurora-bg \.eyebrow, \.aurora-bg \.muted \{ color: var\(--color-ink-soft\); \}/)
})

test('the dark block repeats under prefers-color-scheme', () => {
  const media = block(css, '@media (prefers-color-scheme: dark)')
  expect(declarations(block(media, ':root:not([data-theme="light"])')))
    .toEqual(declarations(block(css, ':root[data-theme="dark"]')))
})

// Rounder corners (the UI redesign): cards 12 px, controls 8 px, chips 6 px.
test('the six radius tokens are 12, 8, 6, 12, 8, 6 px', () => {
  const t = tokens('light')
  expect(['--radius-tarjeta', '--radius-campo', '--radius-pildora', '--consola-radio-tarjeta', '--consola-radio-control',
          '--consola-radio-chico'].map((n) => t[n])).toEqual(['12px', '8px', '6px', '12px', '8px', '6px'])
})

// shadcn's names are aliases of the theme's, declared once in :root so both themes follow them.
test("shadcn's variables alias the theme tokens, and --radius is 0.5rem", () => {
  const t = declarations(block(css, ':root {'))
  const aliases = {
    '--background': '--color-canvas', '--foreground': '--color-ink',
    '--card': '--color-canvas-elevated', '--card-foreground': '--color-ink',
    '--popover': '--color-canvas-elevated', '--popover-foreground': '--color-ink',
    '--primary': '--color-primario', '--primary-foreground': '--color-sobre-primario',
    '--secondary': '--color-suave', '--secondary-foreground': '--color-ink',
    '--muted': '--color-suave', '--muted-foreground': '--color-ink-dim',
    '--accent': '--color-suave', '--accent-foreground': '--color-ink',
    '--destructive': '--color-estado-mal',
    '--border': '--color-rule', '--input': '--color-rule-fuerte', '--ring': '--color-acento-texto',
    '--chart-1': '--series', '--chart-2': '--ordinal-1', '--chart-3': '--ordinal-2', '--chart-4': '--ordinal-3', '--chart-5': '--ordinal-4',
    '--sidebar': '--color-lateral', '--sidebar-foreground': '--color-ink', '--sidebar-border': '--color-rule',
    '--sidebar-ring': '--color-acento-texto', '--sidebar-primary': '--color-primario',
    '--sidebar-primary-foreground': '--color-sobre-primario', '--sidebar-accent': '--color-canvas-elevated',
    '--sidebar-accent-foreground': '--color-ink',
  }
  for (const [name, token] of Object.entries(aliases)) expect(t[name], name).toBe(`var(${token})`)
  expect(t['--radius']).toBe('0.5rem')
})

test('the soft, side and strong-rule colours and the primary pair are set in every theme block', () => {
  const dark = {
    '--color-primario': '#f2f1ec', '--color-sobre-primario': '#121211', '--color-suave': '#242422',
    '--color-lateral': '#161615', '--color-rule-fuerte': 'rgba(242, 241, 236, 0.17)',
  }
  const light = {
    '--color-primario': '#0a0a0a', '--color-sobre-primario': '#ffffff', '--color-suave': '#f2f2ef',
    '--color-lateral': '#f3f3ef', '--color-rule-fuerte': 'rgba(10, 10, 10, 0.15)',
  }
  const media = block(css, '@media (prefers-color-scheme: dark)')
  const blocks = [[':root {', light, css], [':root[data-theme="dark"]', dark, css],
    [':root:not([data-theme="light"])', dark, media]]
  for (const [head, expected, from] of blocks) {
    const found = declarations(block(from, head))
    for (const [name, value] of Object.entries(expected)) expect(found[name], `${head} ${name}`).toBe(value)
  }
})

test('fonts are self-hosted', () => {
  expect(css).not.toMatch(/fonts\.(googleapis|gstatic)\.com/)
  expect(css).toMatch(/url\(["']?fonts\/Inter\.woff2/)
  expect(css).toMatch(/url\(["']?fonts\/BigShoulders\.woff2/)
})

test('the chart series colour and ordinal ramp are fixed per theme', () => {
  const light = tokens('light')
  expect([light['--series'], ...[1, 2, 3, 4].map((i) => light[`--ordinal-${i}`])])
    .toEqual(['#7039e6', '#b3a0fb', '#9475f5', '#7039e6', '#5126b0'])
  for (const dark of [tokens('dark'), declarations(block(block(css, '@media (prefers-color-scheme: dark)'), ':root:not([data-theme="light"])'))])
    expect([dark['--series'], ...[1, 2, 3, 4].map((i) => dark[`--ordinal-${i}`])])
      .toEqual(['#a48bf0', '#5b3aa8', '#7c5cd6', '#a48bf0', '#d4c8ff'])
})
