# UI redesign, phase 0 (foundation) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tailwind 4 and shadcn/ui are in the shared kit and both apps, the theme carries shadcn's variables and the
new radii, and the kit's base components are rebuilt on shadcn with the same names and props, so every screen takes
the new skin while no screen's structure changes.

**Architecture:** One Tailwind entry in the kit (`ui/src/tailwind.css`) fixes the cascade: `theme, vendor, legacy,
base, components, utilities`. Each app's own `index.css` imports it and puts its existing sheets into `legacy`, so
today's screens behave as before and a kit component's utilities win over them. `tokens.css` stays the one source of
colour; shadcn's variables are one-level aliases of its tokens.

**Tech Stack:** React 19, Vite 8, Vitest 5 (node, `renderToStaticMarkup`), Tailwind CSS 4, shadcn/ui (JavaScript),
Radix UI, lucide-react.

**Spec:** `docs/superpowers/specs/2026-11-23-ui-redesign-shadcn-design.md` (§4.3, §4.4, §4.5, §7, §8.1, §8.3, §9
phase 0, §10 risks). Phases 1–4 get their own plans.

All paths below are relative to `.camarones/` unless they start with `docs/`, `tests/`, `.claude/` or `README.md`.

## Global Constraints

- AGENTS.md in full: macOS, Windows and Linux; test first; es + en for every string; conventional commits; **no AI
  co-author or "Generated with" line**; stage only this work's hunks.
- Exact versions, no ranges, in **both** `desktop/renderer/package.json` and `portal/app/package.json`:
  `tailwindcss` 4.3.5, `@tailwindcss/vite` 4.3.5, `tw-animate-css` 1.4.0 (devDependencies); `radix-ui` 1.8.1,
  `lucide-react` 1.78.0, `class-variance-authority` 0.7.1, `clsx` 2.1.1, `tailwind-merge` 3.7.1 (dependencies).
  The `shadcn` CLI (4.23.0) is run with `npx`, never added as a dependency.
- No screen's structure changes in this phase: same elements, same text, same addresses. Only the kit components'
  look and the tokens change.
- Canvas colours stay `#fafaf7` (light) and `#121211` (dark). Primary is the ink (`#0a0a0a` / `#f2f1ec`). The focus
  ring is `--color-acento-texto`. Radii: cards 12 px, controls 8 px, chips 6 px.
- Colours come only from tokens: no raw colour in CSS, JSX or class names, and **no `dark:` utility** (the window
  may be dark by the system with no `data-theme` attribute; the tokens already follow both).
- No global Tailwind preflight in this phase; the reset is scoped to `[data-slot]` parts.
- Kit components keep their `cu-*` class names, **first in the class attribute and in today's order**, as hooks.
- No request to a third party at run time; fonts stay self-hosted.
- Both committed builds (`desktop/renderer-build`, `portal/app-build`) are rebuilt and committed with every task
  that changes them. CI compares them on `ubuntu-latest`.
- `VERSIONS["kit"]` becomes `4.98.0` once, in the last task.
- Pushing the branch needs the user's go-ahead.

## Review Focus

1. **A window that is dark by the system, with no `data-theme` attribute**: kit components must be dark too. Pinned
   in Task 3 (no `dark:` utility in the kit; shadcn aliases resolve through tokens that the media block changes).
2. **Third-party styles after the legacy sheets move into a layer** (the plan's canvas, the terminals, the portal's
   pipeline): the app's overrides of xyflow and xterm must keep winning. Pinned in Task 1 (vendor wrappers, layer
   order test) and looked at in Task 5's screenshot pass.
3. **Keyboard focus on a rebuilt control**: one visible ring, in both themes. Pinned in Task 3 (no `outline-none` or
   `outline-hidden` in the kit's components; the kit's single `:focus-visible` rule stays).
4. **A person who asked for less motion**: tooltips and any `tw-animate-css` animation stand still. Pinned in Task 1
   (the reduced-motion rule in `tailwind.css`).
5. **A machine with no network**: the built CSS and JS reference nothing outside the build. Pinned in Task 1 (no
   `http` URL in the kit's CSS) and by the existing `test_nothing_outside_the_build`.

## Amendments during execution (2026-11-23)

Found by comparing 70 screens of the old and the new build side by side after Task 1. Where a task's text below
says otherwise, these win.

- **No `vendor` layer.** The xyflow and xterm wrappers import into `layer(legacy)`, and the order is
  `theme, legacy, base, components, utilities`. With a layer of their own below `legacy`, the portal's element rule
  for `button` beat xyflow's class rules (the pipeline's zoom buttons turned black) and the canvas's handles lost
  their pointer events.
- **Legacy keyframes never share a name with Tailwind's or `tw-animate-css`'s** (`spin`, `ping`, `pulse`, `bounce`,
  `enter`, `exit`, `accordion-down`, `accordion-up`, `collapsible-down`, `collapsible-up`, `caret-blink`): the
  portal's `enter` and `pulse` become `pt-enter` and `pt-pulse`, and a test keeps the names apart.
- **Legacy class names never equal a bare-word utility** (`grid`, `table`, `hidden`, `outline`, `running`…): Task 3
  adds the test, with `sr-only` and `running` allowed and why.
- The push and the Linux-CI comparison (Task 1, step 9) happen once, after Task 5. The screenshot comparisons are
  run by the controller after each task that changes the look, old build against new on the same day and machine.

---

### Task 1: Tailwind in both builds, with the cascade fixed

**Files:**
- Modify: `desktop/renderer/package.json`, `desktop/renderer/package-lock.json`, `portal/app/package.json`,
  `portal/app/package-lock.json`
- Modify: `ui/vite.js` (`uiResolve.dedupe`), `desktop/renderer/vite.config.js`, `portal/app/vite.config.js`
- Create: `ui/src/tailwind.css`, `ui/src/tailwind.test.js`
- Create: `desktop/renderer/src/index.css`, `portal/app/src/index.css`
- Create: `desktop/renderer/src/sections/canvas-vendor.css`, `desktop/renderer/src/sections/terms-vendor.css`,
  `portal/app/src/pipeline-vendor.css`
- Modify: `desktop/renderer/src/main.jsx`, `desktop/renderer/src/sections/Canvas.jsx`,
  `desktop/renderer/src/sections/Terms.jsx`, `portal/app/src/main.jsx`, `portal/app/src/shell/Shell.jsx`,
  `portal/app/src/Pipeline.jsx`
- Test: `ui/src/tailwind.test.js`, `desktop/renderer/src/style.test.js`, `portal/app/src/styles.test.js`

**Interfaces:**
- Produces: `@camaron/ui/tailwind.css`, imported once by each app's `src/index.css`. Layer names `theme`, `vendor`,
  `legacy`, `base`, `components`, `utilities`, in that order. Theme keys later tasks use as utilities:
  `background`, `foreground`, `card`, `card-foreground`, `popover`, `popover-foreground`, `primary`,
  `primary-foreground`, `secondary`, `secondary-foreground`, `muted`, `muted-foreground`, `accent`,
  `accent-foreground`, `destructive`, `border`, `input`, `ring`, `sidebar` and its seven companions, `chart-1…5`;
  radius steps from `--radius`. These are the **only** colour utilities: Tailwind's default palette is switched
  off. `font-sans` and `font-mono` already resolve to the kit's fonts, because `tokens.css` (unlayered) defines
  `--font-sans` and `--font-mono` and wins over Tailwind's theme layer: they are not mapped.
- Consumes: nothing.

- [ ] **Step 1: Write the failing tests**

`ui/src/tailwind.test.js` (runs with the portal's Vitest, as every kit test does):

```js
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
```

In each app's style test add: `index.css` imports `@camaron/ui/tailwind.css` first and every legacy sheet with
`layer(legacy)` (desktop: `@camaron/ui/ui.css`, `./app.css`; portal: `@camaron/ui/ui.css`, `./portal.css`,
`./styles.css`, `./shell/shell.css`, `./views/views.css`); each `*-vendor.css` is a single
`@import "<package sheet>" layer(vendor);`; and no non-test `.js`/`.jsx` under `src` imports a `.css` other than
`./index.css` or a `*-vendor.css`.

- [ ] **Step 2: Run them and see them fail**

Run: `npm ci && npx vitest run src/style.test.js` in `desktop/renderer`; `npm ci && npx vitest run src/styles.test.js ../../ui/src/tailwind.test.js` in `portal/app`.
Expected: FAIL (no `tailwind.css`, no `index.css`).

- [ ] **Step 3: Add the packages and the plugin**

`npm install --save-exact` the packages of Global Constraints in both apps (the three Tailwind ones with
`--save-dev`). Add `tailwindcss()` from `@tailwindcss/vite` to both `vite.config.js` plugin lists. Add `radix-ui`,
`lucide-react`, `class-variance-authority`, `clsx` and `tailwind-merge` to `uiResolve.dedupe` in `ui/vite.js` (the
kit has no `package.json`: its imports resolve from the app that builds).

- [ ] **Step 4: Write `ui/src/tailwind.css`**

In this order: the `@layer` statement of the test; `@import "tailwindcss/theme.css" layer(theme);`
`@import "tailwindcss/utilities.css" layer(utilities);` `@import "tw-animate-css";`; the three `@source` lines;
`@theme { --color-*: initial; }` (no default palette); one `@theme inline` block mapping each key of **Interfaces**
to its variable (`--color-background: var(--background)` …, `--radius-sm: calc(var(--radius) - 2px)`,
`--radius-md: var(--radius)`, `--radius-lg: calc(var(--radius) + 4px)`); in `@layer base` the scoped reset
`:where([data-slot]) { box-sizing: border-box; margin: 0; padding: 0; border: 0 solid var(--border); font: inherit; color: inherit; background: transparent; }`
and the reduced-motion rule of the test. No `@custom-variant dark`.

- [ ] **Step 5: Write each app's `index.css`, the vendor wrappers, and move the imports**

`main.jsx` of each app imports only `./index.css`. `Shell.jsx` loses its three CSS imports. `Canvas.jsx`,
`Terms.jsx` and `Pipeline.jsx` import their `*-vendor.css` instead of the package's sheet (the chunk split stays).

- [ ] **Step 6: Run the suites and build**

Run in both apps: `npm test && npm run build`.
Expected: PASS; `git status --porcelain` shows the two build folders changed and nothing else unexpected.

- [ ] **Step 7: See that no screen moved**

Capture the app and the portal as in Task 5, Step 4, and compare with the baseline. Expected: no visible change at
all (no component uses a utility yet). A difference here is a cascade mistake: fix it before going on.

- [ ] **Step 8: Commit**

```bash
git add .camarones/ui .camarones/desktop/renderer .camarones/desktop/renderer-build .camarones/portal/app .camarones/portal/app-build
git commit -m "build(ui): Tailwind 4 in both apps, legacy CSS in its own layer"
```

- [ ] **Step 9: Prove a macOS build equals Linux CI's** (spec §10, first risk)

With the user's go-ahead, push the branch and read the `portal` and `renderer` jobs of
`.github/workflows/tests.yml`. Expected: "the committed build matches its source" passes in both. If it fails with
a diff in the CSS only, stop and report: the spec's fallback (builds produced by one documented Linux step) is the
user's call to take.

### Task 2: The theme — shadcn's variables, the radii, two renames

**Files:**
- Modify: `ui/theme/tokens.css`, `ui/theme/tokens.test.js`
- Modify: `ui/src/ui.css`, `desktop/renderer/src/app.css`, `portal/app/src/portal.css`, and every portal file that
  uses `var(--muted)`, `var(--accent)` or `var(--on-accent)` (81, 2 and 1 uses)
- Test: `ui/theme/tokens.test.js`, `ui/src/style.test.js`, `portal/app/src/styles.test.js`

**Interfaces:**
- Produces, in `tokens.css` (light / dark, in all three blocks): `--color-primario` `#0a0a0a` / `#f2f1ec` and
  `--color-sobre-primario` `#ffffff` / `#121211` (today's `--color-accent` and `--color-on-accent`, renamed);
  `--color-suave` `#f2f2ef` / `#242422`; `--color-lateral` `#f3f3ef` / `#161615`; `--color-rule-fuerte`
  `rgba(10, 10, 10, 0.15)` / `rgba(242, 241, 236, 0.17)`; `--radius-tarjeta` 12px, `--radius-campo` 8px,
  `--radius-pildora` 6px, `--consola-radio-tarjeta` 12px, `--consola-radio-control` 8px, `--consola-radio-chico`
  6px; and, declared once in `:root`, `--radius: 0.5rem` and shadcn's aliases:

  | Variable | Alias of |
  |---|---|
  | `--background`, `--foreground` | `--color-canvas`, `--color-ink` |
  | `--card`, `--popover` (and their `-foreground`) | `--color-canvas-elevated` (`--color-ink`) |
  | `--primary`, `--primary-foreground` | `--color-primario`, `--color-sobre-primario` |
  | `--secondary`, `--muted`, `--accent` | `--color-suave` |
  | `--secondary-foreground`, `--accent-foreground` | `--color-ink` |
  | `--muted-foreground` | `--color-ink-dim` |
  | `--destructive` | `--color-estado-mal` |
  | `--border`, `--input`, `--ring` | `--color-rule`, `--color-rule-fuerte`, `--color-acento-texto` |
  | `--chart-1`, `--chart-2…5` | `--series`, `--ordinal-1…4` |
  | `--sidebar`, `--sidebar-foreground`, `--sidebar-border`, `--sidebar-ring` | `--color-lateral`, `--color-ink`, `--color-rule`, `--color-acento-texto` |
  | `--sidebar-primary`, `--sidebar-primary-foreground` | `--color-primario`, `--color-sobre-primario` |
  | `--sidebar-accent`, `--sidebar-accent-foreground` | `--color-canvas-elevated`, `--color-ink` |

- The portal's own aliases that share a shadcn name are renamed: `--muted` → `--ink-3`, `--accent` → `--strong`,
  `--on-accent` → `--on-strong`.

- [ ] **Step 1: Change the tests first** (`ui/theme/tokens.test.js`)

  - The contrast test adds `--color-suave` and `--color-lateral` to the surfaces, and checks
    `--color-sobre-primario` on `--color-primario`.
  - Replace "radii stay square" with a test that the six radius tokens equal exactly 12, 8, 6, 12, 8, 6 px.
  - New test: every row of the table above, read from `:root`, is exactly `var(<its token>)`, and `--radius` is
    `0.5rem`.
  - New test: the three new colour tokens exist with the values above in `:root`, in `:root[data-theme="dark"]` and
    in the media block.
  - In `ui/src/style.test.js` and the two apps' style tests: no file contains `--color-accent` or
    `--color-on-accent`; the portal's sheets define no `--muted`, `--accent` or `--on-accent`.

- [ ] **Step 2: Run them and see them fail**

Run: `npx vitest run ../../ui/theme/tokens.test.js ../../ui/src/style.test.js src/styles.test.js` in `portal/app`;
`npx vitest run src/style.test.js` in `desktop/renderer`. Expected: FAIL on each new assertion.

- [ ] **Step 3: Change `tokens.css` and rename the uses**

The nine uses of the old accent pair are in `ui/src/ui.css` (3 lines), `desktop/renderer/src/app.css` (4 lines) and
`portal/app/src/portal.css` (1 line); the portal's three aliases are defined in `portal.css` lines 7–8.

- [ ] **Step 4: Run the suites, build, look**

Run in both apps: `npm test && npm run build`. Expected: PASS. Capture a few screens: corners are rounder
everywhere; nothing else changed; text in the portal that used `--muted` is still grey text.

- [ ] **Step 5: Commit**

```bash
git add .camarones/ui .camarones/desktop/renderer/src .camarones/desktop/renderer-build .camarones/portal/app/src .camarones/portal/app-build
git commit -m "feat(ui): the theme carries shadcn's variables and rounder corners"
```

### Task 3: The kit's base components on shadcn, icons, and `Hint`

**Files:**
- Create: `ui/components.json`, `ui/src/lib/utils.js`, `ui/src/components/ui/*.jsx` (button, badge, card, alert,
  input, label, skeleton, kbd, breadcrumb, tooltip)
- Create: `ui/src/hint.jsx`, `ui/src/hint.test.jsx`, `ui/src/icons.js`, `ui/src/icons.test.jsx`
- Modify: `ui/src/components.jsx`, `ui/src/components.test.jsx`, `ui/src/index.js`, `ui/src/ui.css`,
  `ui/src/style.test.js`
- Modify: the app tests that pin a whole `class="…"` attribute of a kit component (26 test files name `cu-*`
  classes; most use `toContain` and need no change)

**Interfaces:**
- Consumes: Task 1's utilities and Task 2's variables.
- Produces (all exported from `@camaron/ui`):
  - The thirteen components of today, **same names, props, element types, roles and thrown errors**: `Brand`,
    `Button`, `Chip`, `TrustPill`, `Keys`, `Card`, `Aviso`, `EmptyState`, `Skeleton`, `Thinking`, `Field`,
    `Breadcrumbs`, `SkipLink`. Each root also carries `data-slot` (`button`, `chip`, `trust`, `keys`, `card`,
    `aviso`, `empty`, `skeleton`, `field`, `crumbs`) and its variant as data: `data-variant` and `data-size` on
    `Button`, `data-state` on `Chip`, `data-trust` on `TrustPill`, `data-tone` on `Aviso`.
  - `Hint({ text: string, side?: 'top' | 'right' | 'bottom' | 'left', children: ReactElement })`.
  - `Icon({ name: keyof ICONS, size?: number = 16, label?: string, className?: string })` and `ICONS`.
  - `cn(...classes)` from `ui/src/lib/utils.js`.

Sizes and looks the tests cannot derive:

| Component | shadcn base | Decided |
|---|---|---|
| `Button` | button | default 32 px high (`h-8`), `sm` 28 px (`h-7`), 13 px medium text, 8 px radius. `primary` filled with `primary`; `secondary` outlined on `card`; `ghost` no border; `danger` outlined, text `destructive`. Keeps `type="button"`, renders `<a>` with `href`, passes `aria-busy` and `disabled` |
| `Chip` | badge | 22 px high, 6 px radius, soft fill; `ok`, `warn`, `info`, `bad` colour the text with the state tokens (`info` with `--color-acento-texto`) |
| `TrustPill` | badge | as `Chip`; `draft` has a dashed border; a link when `href` |
| `Keys` | kbd | one `<kbd>` per key |
| `Card` | card | 12 px radius, 1 px `border`, `card` fill, the same column flex and gap as today |
| `Aviso` | alert | parts `title`, `body`, `detail` (`<code>`), `action`; `role="alert"` for `error`, `status` otherwise; the tone colours the title only |
| `EmptyState`, `Skeleton`, `Field` | —, skeleton, label + input | as today in structure |
| `Breadcrumbs` | breadcrumb | the separator is `Icon name="next"` (14 px, hidden from assistive technology) instead of the `→` glyph |
| `Brand`, `Thinking`, `SkipLink` | none | unchanged markup; `Thinking` keeps its CSS animation in `ui.css` |

`ICONS` starts with what this phase draws and grows one concept at a time: `next` ChevronRight, `close` X, `ok`
Check, `warn` TriangleAlert, `bad` CircleAlert, `info` Info, `external` ExternalLink, `search` Search, `help`
CircleHelp.

- [ ] **Step 1: Rewrite the component tests first** (`ui/src/components.test.jsx`)

Keep every behavioural assertion of today (element, text, `href`, roles, `aria-current`, the thrown errors, the
skip link's exact markup). Replace whole-attribute class checks with these three per component, shown for `Button`:

```js
test.each(['primary', 'secondary', 'ghost', 'danger'])('Button %s is a real button that says its variant', (variant) => {
  const out = html(<Button variant={variant}>Confirmar</Button>)
  expect(out).toMatch(/^<button [^>]*type="button"/)
  expect(out).toContain('data-slot="button"')
  expect(out).toContain(`data-variant="${variant}"`)
  expect(out).toContain(`class="cu-btn cu-btn--${variant} `)        // the hooks first, then utilities
  expect(out).toMatch(/>Confirmar<\/button>$/)
})
test('a small Button says so and keeps its hook order', () => {
  const out = html(<Button size="sm">Editar</Button>)
  expect(out).toContain('data-size="sm"')
  expect(out).toContain('class="cu-btn cu-btn--secondary cu-btn--sm ')
})
```

`ui/src/hint.test.jsx`:

```js
test('a hint is in the page for who cannot hover', () => {
  const out = html(<Hint text="Líneas cubiertas por tests"><button type="button">80 %</button></Hint>)
  const id = out.match(/aria-describedby="([^"]+)"/)?.[1]
  expect(id).toBeTruthy()
  expect(out).toContain(`id="${id}"`)
  expect(out.split('Líneas cubiertas por tests').length - 1).toBe(1)    // once: the closed tooltip renders nothing
  expect(out).toContain('>80 %</button>')
})
test('a hint without text draws only its child', () => {
  expect(html(<Hint text=""><button type="button">x</button></Hint>)).toBe('<button type="button">x</button>')
})
```

`ui/src/icons.test.jsx`:

```js
test('an icon beside its word is hidden from assistive technology', () => {
  const out = html(<Icon name="next" />)
  expect(out).toMatch(/^<svg /)
  expect(out).toContain('aria-hidden="true"')
  expect(out).toContain('width="16"')
  expect(out).toContain('stroke-width="1.5"')
})
test('an icon alone carries its label', () => {
  const out = html(<Icon name="close" label="Cerrar" />)
  expect(out).toContain('role="img"')
  expect(out).toContain('aria-label="Cerrar"')
  expect(out).not.toContain('aria-hidden')
})
test('an unknown name is a programming error', () => {
  expect(() => html(<Icon name="nope" />)).toThrow(/nope/)
})
test('one icon per concept', () => {
  expect(new Set(Object.values(ICONS)).size).toBe(Object.keys(ICONS).length)
})
```

In `ui/src/style.test.js`, over every file of `ui/src/components/ui/` and `ui/src/components.jsx`, `hint.jsx`,
`icons.js`: no `dark:`; no raw colour (the existing regex, plus `-\[#`); no `outline-none` or `outline-hidden`;
and the smallest control is a 24 px target (`button.jsx`'s `sm` size contains `h-7`). Drop the two assertions that
read `.cu-btn--sm` and `.cu-crumbs a` from `ui.css`; keep the focus-ring, skip-link and thinking-shimmer ones.

- [ ] **Step 2: Run them and see them fail**

Run: `npx vitest run ../../ui/src` in `portal/app`. Expected: FAIL (no `data-slot`, no `Hint`, no `Icon`).

- [ ] **Step 3: Bring in shadcn's components**

`ui/components.json`: style `new-york`, `tsx: false`, `rsc: false`, CSS variables on, CSS file `src/tailwind.css`,
icon library `lucide`, aliases resolving into `ui/src` (`components` → `src/components`, `ui` →
`src/components/ui`, `utils` → `src/lib/utils`). Add the ten components with `npx shadcn@4.23.0 add …` run from an
app that has `node_modules` (or copy each one's source from `npx shadcn@4.23.0 view <name>`), then in every copied
file: delete each `dark:` class and each `outline-none` / `outline-hidden` and ring utility (the kit's one
`:focus-visible` rule draws the ring), and keep `data-slot`.

- [ ] **Step 4: Rebuild `components.jsx`, add `hint.jsx` and `icons.js`, export them**

`Hint` uses shadcn's `Tooltip` (which brings its own provider), gives the child `aria-describedby` through `useId`,
and renders the text in a visually hidden node with that id next to the child. `Icon` throws
`Error('unknown icon: <name>')`, draws with `strokeWidth={1.5}`.

- [ ] **Step 5: Delete from `ui.css` the rules of the rebuilt components**

Remove the blocks for `.cu-btn*`, `.cu-chip*`, `.cu-trust*`, `.cu-keys`, `.cu-kbd`, `.cu-card`, `.cu-aviso*`,
`.cu-empty*`, `.cu-skel*`, `.cu-field*`, `.cu-input`, `.cu-flag`, `.cu-crumbs*`. Keep: the focus ring, `.cu-skip`,
`.cu-brand*`, `.cu-thinking` and its keyframes, the chart kit, and every block of `health.jsx`, `libs.jsx` and
`plancost.jsx` (later phases).

- [ ] **Step 6: Run everything, fix the tests that pinned a whole class attribute**

Run in both apps: `npm test`. Expected: the only failures are assertions of the form `class="cu-… "` with a
closing quote; loosen each to the hook prefix (as in Step 1) without changing what it means. Then PASS.

- [ ] **Step 7: Build, look, commit**

Run: `npm run build` in both apps. Capture as in Task 5, Step 4: buttons, chips, cards, notices, fields and
breadcrumbs have the new look on every screen, in both themes and in a window dark by the system; focus shows one
ring; nothing overlaps or is cut that was not in the baseline.

```bash
git add -A .camarones/ui .camarones/desktop/renderer .camarones/desktop/renderer-build .camarones/portal/app .camarones/portal/app-build
git commit -m "feat(ui): the kit's base components are shadcn's, with lucide icons and a Hint"
```

### Task 4: The words audit

**Files:**
- Create: `ui/src/words.js`, `ui/src/words.test.js`
- Create: `desktop/renderer/src/words.json`, `desktop/renderer/src/words.test.js`
- Create: `portal/app/src/words.json`, `portal/app/src/words.test.js` (the portal's dictionaries and the kit's
  `ui/i18n/index.js`)

**Interfaces:**
- Produces, in `ui/src/words.js` (pure, no imports):
  - `KINDS`: `['hint', 'empty', 'error', 'decision', 'tour', 'guide', 'chat', 'status', 'aria']`
  - `longKeys(dict: { [lang: string]: { [key: string]: string } }, min = 8): string[]` — the keys whose text has
    `min` or more words in **any** language, sorted; words are split on whitespace and a `{placeholder}` is one word
  - `audit({ long: string[], legacy: string[], kinds: { [key: string]: string } }): { unlisted: string[], stale: string[], badKinds: string[] }`
    — `unlisted`: long keys in neither list; `stale`: entries of `legacy` or `kinds` that are not long any more (or
    do not exist); `badKinds`: keys whose kind is not in `KINDS`; each list sorted
- `words.json` shape, per app: `{ "ceiling": number, "legacy": string[], "kinds": { [key: string]: string } }`.

- [ ] **Step 1: Write the failing tests**

`ui/src/words.test.js`:

```js
const dict = { es: { a: 'uno dos tres cuatro cinco seis siete ocho', b: 'corto', c: 'x {n} y' },
               en: { a: 'short', b: 'one two three four five six seven eight nine', c: 'x {n} y' } }
test('a key is long when any language has eight words', () => expect(longKeys(dict)).toEqual(['a', 'b']))
test('a placeholder counts as one word', () => expect(longKeys({ es: { p: 'a b c d e f g {muchas palabras aquí}' } })).toEqual(['p']))
test('the audit names what is unlisted, stale or of an unknown kind', () => {
  expect(audit({ long: ['a', 'b', 'c'], legacy: ['a', 'gone'], kinds: { b: 'hint', d: 'tour', c: 'poem' } }))
    .toEqual({ unlisted: [], stale: ['d', 'gone'], badKinds: ['c'] })
})
```

Each app's `words.test.js`: `audit(...)` of its dictionaries against its `words.json` returns three empty lists,
and `legacy.length` is at most `ceiling`. The header comment of the test gives the one command that prints
`longKeys` for that app.

- [ ] **Step 2: Run them and see them fail**

Run: `npx vitest run ../../ui/src/words.test.js src/words.test.js` in `portal/app`, `npx vitest run src/words.test.js`
in `desktop/renderer`. Expected: FAIL (no `words.js`).

- [ ] **Step 3: Implement `longKeys` and `audit`**

- [ ] **Step 4: Write each `words.json` as things are today**

`legacy` is the full output of `longKeys` for that app, `kinds` is `{}`, and `ceiling` is `legacy.length` (about
330 in the desktop app). Later phases move keys out of `legacy` (deleted, shortened, or given a kind) and lower
`ceiling`.

- [ ] **Step 5: Run the suites, commit**

Run in both apps: `npm test`. Expected: PASS.

```bash
git add .camarones/ui/src/words.js .camarones/ui/src/words.test.js .camarones/desktop/renderer/src/words.* .camarones/portal/app/src/words.*
git commit -m "test(ui): a words audit lists every long string, and the list can only shrink"
```

### Task 5: House rules, version, and the whole pass

**Files:**
- Modify: `.claude/skills/cofundo-design-system/CAMARON.md`
- Modify: `AGENTS.md` (§4, the rows for `.camarones/ui/`, `.camarones/portal/` and `.camarones/desktop/`)
- Modify: `lib/common.py` (`VERSIONS["kit"]`), `README.md` (version badge)

**Interfaces:** none.

- [ ] **Step 1: Rewrite CAMARON.md**

It keeps: the wordmark, the dark theme, the brand, breadcrumbs everywhere, the voice, fonts self-hosted, the legal
note, the presentation mode's scale. It changes: **Radii** (12 / 8 / 6 px, as `tokens.test.js` checks); **Icons**
(lucide through `Icon` and `ICONS`, one per concept, 16 px, stroke 1.5, beside a word or with a label; the seven
exceptions go; the shrimp and the skills' emoji stay); **Density** (14 px base, 13 px dense, 28 px figures, 20 px
titles, Big Shoulders only in the wordmark). It gains, copied from the spec: §4.1 (the six rules), §4.2 (the page
pattern), §4.5 (where words go, `Hint`), and three engineering rules: colours only from tokens and no `dark:`
utility; every kit part carries `data-slot`; legacy CSS lives in the `legacy` layer until phase 4.

- [ ] **Step 2: Update AGENTS.md's map and bump the version**

The `.camarones/ui/` row names `components/ui/` (shadcn), `tailwind.css`, `icons.js`, `hint.jsx` and `words.js`.
`VERSIONS["kit"]` → `"4.98.0"`; the README's badge follows. No guide changes: nothing a button does, no address
and no text changed (say so in the commit body, AGENTS §5.1).

- [ ] **Step 3: Run every suite**

```bash
(cd .camarones/portal/app && npm test && npm run build)
(cd .camarones/desktop/renderer && npm test && npm run build)
(cd .camarones/desktop && node --test "test/*.test.cjs")
uv run pytest -n auto
git status --porcelain -- .camarones/portal/app-build .camarones/desktop/renderer-build
```

Expected: all PASS; the last command prints nothing after the builds are committed.

- [ ] **Step 4: The screenshot pass** (spec §8.4)

The baseline (144 screens of kit 4.96.2, both apps, 2026-11-23) and the scripts that took it are in
`/Users/luisaneri/Documents/camarones-documenter/.cache/ui-redesign-2026-11-23/` (`baseline/`, `scripts/`,
`env.sh`; git-ignored). If that folder is gone, the recipe is in the session memory `electron-app-automation.md`:
a scratch `HOME`, `scripts/sandbox.py --dir <scratch>`, Electron with `--remote-debugging-port=0` and
`--user-data-dir`, a CDP client. Never run against a real project or the real `~/.camarones`.

Capture the same addresses at 1440 × 900, light and dark, plus one run with the system dark and no `cam-theme`
picked. For each screen compare with its baseline. Expected: only the kit components' look differs (corners,
button and chip sizes, the breadcrumb separator); every element of the baseline is present and in place; the
plan's canvas, a terminal and the portal's pipeline look as before; no text is cut that was whole.

- [ ] **Step 5: Commit**

```bash
git add .claude/skills/cofundo-design-system/CAMARON.md AGENTS.md README.md .camarones/lib/common.py .camarones/desktop/renderer-build .camarones/portal/app-build
git commit -m "docs(ui): the design rules for the shadcn kit (kit 4.98.0)"
```

- [ ] **Step 6: Push and read CI** (with the user's go-ahead)

Expected: the three-OS pytest matrix, `portal`, `renderer` and the desktop node tests are green.
