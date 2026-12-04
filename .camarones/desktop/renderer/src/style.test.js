import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, test } from 'vitest'
import { classesByLayer } from '@camaron/ui/csslayers.js'

// The app's own CSS takes every colour from the theme and keeps the focus ring of the shared kit (ui/src/ui.css).
const css = readFileSync(new URL('./app.css', import.meta.url), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '')
const rule = (sel) => css.match(new RegExp(`${sel.replace(/[.>]/g, (c) => '\\' + c)}\\s*\\{([^}]*)\\}`))[1]
const px = (body, prop) => parseFloat((body.match(new RegExp(`(?:^|[\\s;])${prop}:\\s*([\\d.]+)rem`)) || [0, 0])[1]) * 16

test('no raw colours', () => {
  expect(css.match(/#[0-9a-f]{3,8}\b|rgba?\(\s*\d/gi) ?? []).toEqual([])
})

test('the primary pair has its new names', () => {
  expect(css).not.toMatch(/--color-(on-)?accent\b/)
})

// WCAG 2.4.7: a rule that drops the outline gives the focus another visible mark (a border or a shadow) itself.
test('nothing hides the focus', () => {
  for (const [, sel, body] of css.matchAll(/([^{}]+)\{([^}]*outline:\s*(?:none|0)\b[^}]*)\}/g)) {
    expect(sel, sel.trim()).toMatch(/:focus/)
    expect(body, sel.trim()).toMatch(/box-shadow|border/)
  }
})

test('the hints and the palette do not move for who asked for less motion', () => {
  expect(css).toMatch(/@media \(prefers-reduced-motion: reduce\)\s*\{[^}]*\.dk-hint\s*\{\s*transition:\s*none/)
})

// WCAG 2.5.8: the sidebar links, the projects of the rail, the folds and the labelled checkboxes are 24 px or more.
test.each([['.dk-nav', 'min-height'], ['.dk-proj', 'height'], ['.dk-fold > summary', 'min-height'], ['.dk-check', 'min-height'],
  ['.dk-unit-main > a', 'min-height'], ['.dk-back', 'min-height']])(
  '%s is a 24 px target', (sel, prop) => {
    expect(px(rule(sel), prop)).toBeGreaterThanOrEqual(24)
  })

// main (d2c94ca): the system draws the window controls over the header, so the header drags the window and leaves
// them their room (macOS traffic lights left, Windows / Linux right); the hub's bar does the same.
test.each(['.dk-top', '.dk-titlebar'])('%s is the window\'s title bar', (sel) => {
  const body = rule(sel)
  expect(body).toMatch(/-webkit-app-region:\s*drag/)
  expect(body).toMatch(/padding:[^;]*env\(titlebar-area-width[^;]*env\(titlebar-area-x/)
  const noDrag = css.match(new RegExp(sel.replace('.', '\\.') + ' :is\\(([^)]*)\\)\\s*\\{([^}]*)\\}'))
  expect(noDrag?.[1]).toContain('button')
  expect(noDrag?.[2]).toMatch(/-webkit-app-region:\s*no-drag/)
})

// The Board takes the whole window, however wide, and its columns reach the bottom of it.
test('a full page has no width cap and fills the height', () => {
  expect(rule('.dk-page.full')).toMatch(/max-width:\s*none/)
  expect(rule('.dk-page.full')).toMatch(/min-height:\s*100%/)
})

// Docs lays its wikis out in a grid of its own, and Machine's stack input has a class of its own (`.dk-stack-in`): no
// `.dk-stack` rule is left to leak a layout into either.
test('the Docs wikis are a responsive grid and no .dk-stack rule lays anything out', () => {
  expect(rule('.dk-wikis')).toMatch(/repeat\(auto-fill,\s*minmax\(18rem,\s*1fr\)\)/)
  expect(css).not.toMatch(/\.dk-stack\s*\{[^}]*display/)
})

// The Libraries scan: its bar and its tick stand still for who asked for less motion, and the check rests drawn, so
// nothing waits invisible for an animation.
test('the scan\'s bar and tick do not move for who asked for less motion, and the check rests drawn', () => {
  const reduced = css.slice(css.lastIndexOf('@media (prefers-reduced-motion: reduce)'))
  expect(reduced).toMatch(/\.dk-tick \*[^{]*\{\s*animation:\s*none/)
  expect(reduced).toMatch(/\.dk-bar i[^{]*\{[^}]*animation:\s*none/)
  expect(rule('.dk-tick-check')).toMatch(/stroke-dashoffset:\s*0\b/)
})

// The wiki cards: they rise in one after another, the one that runs pulses and glows (on a pseudo-element, so the
// pulse never replaces the card's own rise), a finished one pops its icon in, and all of it stands still for who asked
// for less motion. A long repo name cannot push the card out of its grid track.
test('the wiki cards\' motion is staggered, tone-driven and off for who asked for less motion', () => {
  expect(css).toMatch(/\.dk-wikis > \*\s*\{[^}]*animation:\s*dk-rise[^}]*animation-delay:\s*calc\(var\(--i,\s*0\)\s*\*\s*40ms\)/)
  expect(css).toMatch(/\.dk-wiki\.is-generating\s*\{[^}]*--tone:\s*var\(--color-aurora-amber\)/)
  expect(css).toMatch(/\.dk-wiki\.is-generating \.dk-ico\s*\{[^}]*animation:\s*dk-glow/)
  expect(css).toMatch(/\.dk-wiki\.is-done \.dk-ico\s*\{[^}]*animation:\s*dk-tick-pop/)
  expect(css).toMatch(/\.dk-wiki\s*\{[^}]*min-width:\s*0/)
  const reduced = css.slice(css.lastIndexOf('@media (prefers-reduced-motion: reduce)'))
  expect(reduced).toMatch(/\.dk-wikis > \*[^{]*\.dk-wiki\.is-generating::after[^{]*\.dk-wiki\.is-generating \.dk-ico[^{]*\.dk-wiki\.is-done \.dk-ico[^{]*\{\s*animation:\s*none/)
})

// What moves moves only by transform or opacity (CAMARON.md). The running card's ring is static on its pseudo-element and the
// pseudo-element fades in and out; the Board's `dk-pulse` animates a box-shadow and stays the Board's.
test('the running wiki card pulses by opacity alone, over a static ring', () => {
  const after = css.match(/\.dk-wiki\.is-generating::after\s*\{([^}]*)\}/)[1]
  const name = after.match(/animation:\s*([\w-]+)/)[1]
  expect(name).not.toBe('dk-pulse')
  expect(after).toMatch(/box-shadow:\s*0 0 0 4px color-mix\(in srgb, var\(--tone\) 30%, transparent\)/)
  const body = css.match(new RegExp(`@keyframes ${name}\\s*\\{((?:[^{}]|\\{[^}]*\\})*)\\}`))[1]
  const props = [...body.matchAll(/\{([^}]*)\}/g)].flatMap(([, decls]) => [...decls.matchAll(/([\w-]+)\s*:/g)].map((m) => m[1]))
  expect(props.length).toBeGreaterThan(0)
  expect(new Set(props)).toEqual(new Set(['opacity']))
})

// The shrimp (sections/Shrimp.jsx): its three motions move by transform or opacity alone and stand still for who asked
// for less motion. The tail's group carries a `translate(…)` attribute that a CSS `transform` replaces, so the flick
// repeats that translate: it must stay the favicon's own.
const keyframes = (name) => css.match(new RegExp(`@keyframes ${name}\\s*\\{((?:[^{}]|\\{[^}]*\\})*)\\}`))?.[1] ?? ''
const declared = (body) => [...body.matchAll(/\{([^}]*)\}/g)].flatMap(([, decls]) => [...decls.matchAll(/([\w-]+)\s*:/g)].map((m) => m[1]))

test.each(['dk-shrimp-sway', 'dk-shrimp-flick', 'dk-shrimp-dot'])('%s moves by transform and opacity alone', (name) => {
  const props = declared(keyframes(name))
  expect(props.length).toBeGreaterThan(0)
  expect(props.filter((p) => !['transform', 'opacity'].includes(p))).toEqual([])
})

test('each shrimp state runs its own motion, and none of them runs for who asked for less', () => {
  expect(css).toMatch(/\.dk-shrimp\.thinking \.shrimp-antennae\s*\{[^}]*animation:\s*dk-shrimp-sway 1\.6s ease-in-out infinite/)
  expect(css).toMatch(/\.dk-shrimp\.answering \.shrimp-tail\s*\{[^}]*animation:\s*dk-shrimp-flick \.5s ease-in-out infinite/)
  expect(css).toMatch(/\.dk-shrimp-dots i\s*\{[^}]*animation:\s*dk-shrimp-dot 1\.2s ease-in-out infinite/)
  expect(css).not.toMatch(/\.dk-shrimp\.idle[^{]*\{[^}]*animation/)
  const reduced = css.slice(css.lastIndexOf('@media (prefers-reduced-motion: reduce)'))
  expect(reduced).toMatch(
    /\.dk-shrimp\.thinking \.shrimp-antennae[^{]*\.dk-shrimp\.answering \.shrimp-tail[^{]*\.dk-shrimp-dots i[^{]*\{\s*animation:\s*none/)
})

// A motion that starts or ends away from the drawing's pose snaps when its state begins and ends: both rest at no turn at 0%
// and 100%, the swing happens in between.
test.each(['dk-shrimp-sway', 'dk-shrimp-flick'])('%s starts and ends at the favicon\'s pose', (name) => {
  const body = keyframes(name)
  const rest = body.match(/(?:^|\})\s*0%,\s*100%\s*\{([^}]*)\}/)
  expect(rest, name).not.toBeNull()
  expect(rest[1]).toMatch(/transform:\s*(?:translate\([^)]*\)\s*)?rotate\(0deg\)\s*;?\s*$/)
  const turns = [...body.matchAll(/rotate\((-?[\d.]+)deg\)/g)].map((m) => Number(m[1]))
  expect(Math.min(...turns)).toBeLessThan(0)
  expect(Math.max(...turns)).toBeGreaterThan(0)
})

// The part of an answer not revealed yet keeps its room (hidden, not removed), so the answer never grows while it fills in.
test('the unrevealed rest of an answer is hidden but keeps its place', () => {
  expect(rule('.dk-answer-rest')).toMatch(/visibility:\s*hidden/)
  expect(rule('.dk-answer-rest')).not.toMatch(/display:\s*none/)
})

test('the tail flicks about the apex of its fan, the translate the favicon gives its group', () => {
  const favicon = readFileSync(new URL('../../../portal/app/public/favicon.svg', import.meta.url), 'utf-8')
  const [, x, y] = favicon.match(/class="shrimp-tail"\s+transform="translate\(([\d.]+) ([\d.]+)\)"/)
  const turns = [...keyframes('dk-shrimp-flick').matchAll(/transform:\s*([^;}]*)/g)].map((m) => m[1].trim())
  expect(turns.length).toBeGreaterThan(1)
  for (const t of turns) expect(t).toMatch(new RegExp(`^translate\\(${x}px,\\s*${y}px\\)\\s+rotate\\(`))
  expect(css).toMatch(/\.shrimp-tail\s*\{[^}]*transform-origin:\s*0 0/)
})

test('the shrimp is sized in rem and its dots take their colour from the theme', () => {
  expect(px(rule('.dk-shrimp'), 'width')).toBeGreaterThan(0)
  expect(px(rule('.dk-shrimp'), 'height')).toBeGreaterThan(0)
  expect(rule('.dk-shrimp-dots i')).toMatch(/background:\s*var\(--color-ink-dim\)/)
})

// The spec puts the thinking dots above the head, over the drawing's own box, not beside it; for who asked for less motion
// they go, and the label alone says the state.
test('the dots rise above the shrimp and go for who asked for less motion', () => {
  expect(rule('.dk-shrimp-box')).toMatch(/position:\s*relative/)
  expect(rule('.dk-shrimp-dots')).toMatch(/position:\s*absolute/)
  expect(rule('.dk-shrimp-dots')).toMatch(/bottom:\s*100%/)
  const reduced = css.slice(css.lastIndexOf('@media (prefers-reduced-motion: reduce)'))
  expect(reduced).toMatch(/\.dk-shrimp-dots\s*\{\s*display:\s*none/)
})

// The Docs chat (sections/DocsChat.jsx): beside the page, a column of its own that the page's grid gives room to; in a narrow
// window a drawer over the page. It rises in by transform and opacity, and stands still for who asked for less motion.
const narrowChat = () => css.match(/@media \(max-width: 68rem\)\s*\{((?:[^{}]|\{[^}]*\})*)\}/)[1].match(/\.dk-chat\s*\{([^}]*)\}/)[1]
test('the chat is a column beside the page and a drawer in a narrow window, and rises in only for who wants motion', () => {
  expect(rule('.dk-docs.with-chat')).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)\s+24rem/)
  expect(rule('.dk-docs > .dk-page')).toMatch(/min-width:\s*0/)
  expect(rule('.dk-chat')).toMatch(/animation:\s*dk-rise\b/)
  expect(rule('.dk-chat')).toMatch(/width:\s*24rem/)
  expect(rule('.dk-chat-list')).toMatch(/overflow-y:\s*auto/)
  expect(rule('.dk-chat-list')).toMatch(/min-height:\s*0/)
  const narrow = css.match(/@media \(max-width: 68rem\)\s*\{((?:[^{}]|\{[^}]*\})*)\}/)[1]
  const drawer = narrowChat()
  expect(drawer).toMatch(/width:\s*min\(24rem,\s*100vw\)/)
  expect(drawer).toMatch(/background:\s*var\(--color-canvas-elevated\)/)
  const z = +drawer.match(/z-index:\s*(\d+)/)[1]
  expect(z).toBeGreaterThan(+rule('.dk-term-max').match(/z-index:\s*(\d+)/)[1])
  expect(z).toBeLessThan(+rule('.dk-tour').match(/z-index:\s*(\d+)/)[1])
  expect(narrow).toMatch(/\.dk-docs\.with-chat\s*\{\s*grid-template-columns:\s*minmax\(0,\s*1fr\)/)
  const reduced = css.slice(css.lastIndexOf('@media (prefers-reduced-motion: reduce)'))
  expect(reduced).toMatch(/\.dk-chat\s*\{\s*animation:\s*none/)
})

// The panel takes its rectangle from the main pane (the --dk-main anchor, as the maximised terminal does), never from a sum of
// the shell's sizes: the jobs panel opens and closes under the pane and the pane is what is left. Docked, it keeps the pane's
// padding as its margin; as a drawer it is the pane's right edge, so it never covers the title bar, the jobs bar or the status bar.
test('the chat panel is sized and placed by the main pane, docked and as a drawer', () => {
  const chat = [...css.matchAll(/([^{}]*)\{([^}]*)\}/g)].filter(([, sel]) => /\.dk-chat(?![\w-])/.test(sel)).map(([, , body]) => body)
  expect(chat.length).toBeGreaterThan(2)
  for (const body of chat) {
    expect(body).not.toMatch(/11\.25rem/)
    expect(body).not.toMatch(/calc\(\s*100s?vh/)
  }
  expect(css).toMatch(/\.dk-main\s*\{[^}]*anchor-name:\s*--dk-main/)
  const docked = rule('.dk-chat')
  expect(docked).toMatch(/position:\s*fixed/)
  expect(docked).toMatch(/position-anchor:\s*--dk-main/)
  expect(docked).toMatch(/inset:\s*anchor\(top\)\s+anchor\(right\)\s+anchor\(bottom\)\s+auto/)
  expect(docked).not.toMatch(/(?:^|[\s;])(?:min-)?height:/)
  const drawer = narrowChat()
  expect(drawer).not.toMatch(/(?:^|[\s;])(?:position|position-anchor|inset|top|right|bottom|height):/)   // the pane's rectangle, as docked
  expect(drawer).toMatch(/margin:\s*0/)
})

// The review lives inside Docs: presenting takes the Docs page (the one that holds the review) to the whole height and
// hides its title, the team strip and the tabs, so only the review stays on screen; the review's parts keep their gap.
test('presenting a review hides the Docs chrome around it and keeps the height chain', () => {
  const exact = (sel) => css.match(new RegExp(sel.replace(/[.*+?^${}()|[\]\\>]/g, '\\$&') + '\\s*\\{([^}]*)\\}'))?.[1] ?? ''
  const page = exact('.dk-page:has(.dk-present)')
  expect(page).toMatch(/flex:\s*1/)
  expect(page).toMatch(/min-height:\s*0/)
  const hidden = css.match(/\.dk-page:has\(\.dk-present\)\s*>\s*:is\(([^)]*(?:\([^)]*\))?[^)]*)\)\s*\{([^}]*)\}/)
  expect(hidden?.[2]).toMatch(/display:\s*none/)
  for (const sel of ['h1', '[data-tour="docs-team"]', '.dk-guide-tabs']) expect(hidden?.[1]).toContain(sel)
  expect(css).not.toMatch(/\.dk-present \.dk-page\b/)
  expect(rule('.dk-rv-screen')).toMatch(/display:\s*flex[\s\S]*flex-direction:\s*column/)
})

// An at-rule's blocks (balanced braces), each with where it sits in the stylesheet and its body.
const blocks = (at) => {
  const out = []
  for (let i = css.indexOf(at); i !== -1; i = css.indexOf(at, i + 1)) {
    const open = css.indexOf('{', i)
    let depth = 1
    let j = open + 1
    for (; depth && j < css.length; j++) depth += css[j] === '{' ? 1 : css[j] === '}' ? -1 : 0
    out.push({ start: i, end: j, body: css.slice(open + 1, j - 1) })
  }
  return out
}

// The repo page: its tiles, stack pills and C4 boxes rise only for who did not ask for less motion, by moving and fading.
test('the repo page moves only inside prefers-reduced-motion: no-preference, by transform and opacity alone', () => {
  const motion = blocks('@media (prefers-reduced-motion: no-preference)')
  const inside = motion.map((b) => b.body).join('\n')
  const outside = motion.reduceRight((s, b) => s.slice(0, b.start) + s.slice(b.end), css)
  expect(inside).toMatch(/(?:^|[\s,}])\.dk-tile\s*\{[^}]*animation:/)
  for (const [, sel, body] of outside.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    if (/\.dk-(tile|rp-)/.test(sel)) expect(body, sel.trim()).not.toMatch(/(?:^|[\s;])(?:animation|transition|transform)[\w-]*\s*:/)
  }
  const names = new Set([...inside.matchAll(/\.dk-(?:tile|rp-[\w-]+)[^{]*\{[^}]*animation:\s*([\w-]+)/g)].map((m) => m[1]))
  expect(names.size).toBeGreaterThan(0)
  for (const name of names) {
    const frames = blocks(`@keyframes ${name} `).map((b) => b.body).join('')
    expect(frames, name).not.toBe('')
    for (const [, prop] of frames.matchAll(/([\w-]+)\s*:/g)) expect(['transform', 'opacity'], `${name}: ${prop}`).toContain(prop)
  }
})

test('the bento is a 12-column grid that becomes one column under 1000 px', () => {
  expect(rule('.dk-bento')).toMatch(/display:\s*grid/)
  expect(rule('.dk-bento')).toMatch(/grid-template-columns:\s*repeat\(12,\s*minmax\(0,\s*1fr\)\)/)
  const narrow = blocks('@media (max-width: 1000px)').map((b) => b.body).join('\n')
  expect(narrow).toMatch(/\.dk-bento\s*\{[^}]*grid-template-columns:\s*minmax\(0,\s*1fr\)/)
  expect(narrow).toMatch(/\.dk-tile[^{]*\{[^}]*grid-column:\s*1\s*\/\s*-1/)
})

test('a repo card in the Summary grid takes no 12-column bento span', () => {
  expect(css).toMatch(/\.dk-rc-grid\s*>\s*\.dk-tile\s*\{[^}]*grid-column:\s*auto/)
})

test('the 14 rem width belongs to the Machine stack input only, never to a .dk-stack rule', () => {
  expect(css).not.toMatch(/\.dk-stack\s*\{[^}]*\bwidth:/)
  expect(css).toMatch(/\.dk-stack-in\s*\{[^}]*width:\s*14rem/)
  expect(readFileSync(new URL('./sections/Machine.jsx', import.meta.url), 'utf-8')).toContain('dk-stack-in')
})

test('the repo chip leaves a gap before its clear control', () => {
  expect(css).toMatch(/\.dk-bd-repo-x\s*\{[^}]*margin-inline-start/)
})

// Docs holds the review and the chat: presenting steps the chat's grid aside, so the page is again the pane's own flex child
// and the height chain above holds, and the panel goes with the rest of the app around the review.
test('presenting a review passes through the chat\'s grid and hides the panel', () => {
  expect(css).toMatch(/\.dk-docs:has\(\.dk-present\)\s*\{[^}]*display:\s*contents/)
  expect(css).toMatch(/\.dk:has\(\.dk-present\) \.dk-chat\s*\{[^}]*display:\s*none/)
})

// Tailwind's layers: index.css is the one stylesheet main.jsx imports; the legacy sheets sit in their own layer, the
// libraries' sheets in that layer too, so specificity and order decide as before, so a utility always beats them.
const src = (rel) => readFileSync(new URL(rel, import.meta.url), 'utf-8')

test('index.css imports the Tailwind sheet first and every legacy sheet in the legacy layer', () => {
  const imports = [...src('./index.css').matchAll(/@import\s+"([^"]+)"([^;]*);/g)].map((m) => [m[1], m[2].trim()])
  expect(imports[0][0]).toMatch(/tailwind\.css$/)
  expect(imports.slice(1)).toEqual([[expect.stringMatching(/ui\.css$/), 'layer(legacy)'], ['./app.css', 'layer(legacy)']])
})
// Tailwind scans this app's root by itself; a word only a test names must not become a utility of the build.
test('index.css keeps the app\'s test files out of the class scan', () => {
  expect(src('./index.css')).toContain('@source not "./**/*.test.*";')
})
test.each(['./sections/canvas-vendor.css', './sections/terms-vendor.css'])('%s is one import in the legacy layer', (rel) => {
  expect(src(rel).replace(/\/\*[\s\S]*?\*\//g, '').trim()).toMatch(/^@import "[^"]+\.css" layer\(legacy\);$/)
})
test('no module imports a stylesheet but index.css and the vendor wrappers', () => {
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
  for (const rel of ['./app.css']) {
    const css = readFileSync(new URL(rel, import.meta.url), 'utf-8')
    for (const [, name] of css.matchAll(/@keyframes\s+([\w-]+)/g)) expect(taken, `${rel} ${name}`).not.toContain(name)
  }
})

// A class of a legacy sheet that equals a bare-word Tailwind utility is a utility too, and utilities beat the legacy layer.
test('no class of the app equals a bare-word Tailwind utility', () => {
  const bare = ['absolute', 'relative', 'fixed', 'static', 'sticky', 'block', 'inline', 'flex', 'grid', 'table', 'contents',
    'hidden', 'visible', 'invisible', 'collapse', 'container', 'truncate', 'italic', 'underline', 'uppercase', 'lowercase',
    'capitalize', 'border', 'outline', 'ring', 'shadow', 'blur', 'grayscale', 'invert', 'sepia', 'filter', 'transition',
    'transform', 'resize', 'grow', 'shrink', 'isolate', 'ordinal', 'antialiased', 'paused', 'running']
  const sheets = ['./app.css']
  const read = (rel) => readFileSync(new URL(rel, import.meta.url), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '')
  const allowed = () => false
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
const BUILD = fileURLToPath(new URL('../../renderer-build/assets/', import.meta.url))
const builtCss = readdirSync(BUILD).filter((f) => f.endsWith('.css'))
  .sort((a, b) => Number(b.startsWith('index-')) - Number(a.startsWith('index-')))
  .map((f) => readFileSync(join(BUILD, f), 'utf-8')).join('\n')
const layers = classesByLayer(builtCss)

// A class rule outside every layer would beat them all; it would show here as a layer named ''.
test('the build declares the cascade layers in their order', () => {
  const names = [...layers.keys()]
  expect(names[0] === 'properties' ? names.slice(1) : names).toEqual(['theme', 'legacy', 'base', 'components', 'utilities'])
})

// A utility beats a legacy or vendor class of the same name (xterm's and xyflow's sheets are legacy too).
const SHARED = [
  'sr-only', // the kit's own rule (ui.css) and the utility say the same
]
test('a utility shares its name with a legacy or vendor class only where both say the same', () => {
  const legacy = layers.get('legacy')
  expect([...layers.get('utilities')].filter((c) => legacy.has(c)).sort()).toEqual(SHARED)
})

test('the build\'s CSS asks nothing of another host', () => {
  const css = builtCss.replace(/\/\*[\s\S]*?\*\//g, '')
  expect(css.match(/url\(\s*['"]?\s*(?:https?:|\/\/)[^)]*\)/gi) ?? []).toEqual([])
  expect(css.match(/@import\b[^;]*/g) ?? []).toEqual([])
})

// Tailwind scans this app's root and the kit's src, never a test or a stylesheet: a utility no such file names is there
// because a test or the portal names it (as shadow and ease-in-out were).
test('every utility of the build is named by a file this app ships', () => {
  const walk = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.name === 'node_modules' ? [] : e.isDirectory() ? walk(join(dir, e.name)) : [join(dir, e.name)])
  const roots = ['..', '../../../ui/src'].map((rel) => fileURLToPath(new URL(rel, import.meta.url)))
  const sources = roots.flatMap(walk).filter((f) => !/\.test\.|\.css$|package-lock\.json$/.test(f))
    .map((f) => readFileSync(f, 'utf-8')).join('\n')
  const named = (c) => new RegExp(`(?<![\\w-])${c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\w-])`).test(sources)
  expect([...layers.get('utilities')].filter((c) => !named(c))).toEqual([])
})
