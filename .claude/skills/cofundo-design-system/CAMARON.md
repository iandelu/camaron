# Camarón portal: how this design system is adapted

The Camarón portal (`.camarones/portal/app/`) uses Cofundo's visual language: tokens, type, components and the
console density. The product stays **Camarón**. Where this note and the rest of the package differ, this note wins
for the portal.

- **Wordmark**: «camarón», lowercase, Big Shoulders 700. No «cofundo» wordmark and no Bricolage Grotesque. The
  favicon stays `portal/app/public/favicon.svg`: the shrimp, coral (`--color-aurora-coral`) on an ink tile. It is
  the one drawing of the mark; `scripts/icons.py` renders the desktop app's icons from it (`desktop/icon.png`, and
  `desktop/icon-mac.png` on the dock's grid). Change the favicon, run the script, commit all three.
- **Dark theme**: allowed. The package has none; Camarón derives one in `.camarones/ui/theme/tokens.css` (same
  token names, values chosen to keep 4.5:1 for text). `ui/theme/tokens.test.js` enforces the contrast in both themes.
- **Radii**: cards and dialogs 12px, controls (buttons, fields, notices) 8px, chips, trust pills and keys 6px; no
  pills. The `--radius-*` and `--consola-radio-*` tokens carry them (`--radius` is `0.5rem`) and `tokens.test.js`
  checks the six values.
- **Brand**: the wordmark with the project name stacked under it, small and dim (`Brand` in `.camarones/ui`).
- **Breadcrumbs** on every view, in the portal and in the desktop app (13px, a chevron icon between steps).
- **Voice**: the kit's `AGENTS.md` §3 (the intern shrimp: at most one joke per screen, none in errors, warnings,
  decisions or destructive actions; every string in `es` and `en`). Cofundo's copy rules that agree with it apply
  too: no copy without a way out ("No data", "Something went wrong"), a server rejection shown as it is, figures from
  real data only, buttons that say what happens.
- **Legal rules**: the package's three legal rules are about Cofundo's sales product and do not apply here.
- **Fonts**: self-hosted in `.camarones/ui/theme/fonts/` (OFL). Never Google Fonts: the portal is deployed on
  internal networks and makes no request to third parties.
- **Density**: the portal is a console. Base type 14px, 13px in dense tables and second lines, 28px figures, 20px
  page titles, regular and medium weights (semibold only for titles and figures). Big Shoulders stays in the
  wordmark and in the presentation mode below; it leaves page titles. Display sizes (`--text-display-*`) are for the
  Home hero only. This is the scale a redesigned screen takes; a screen not yet redesigned keeps the old one (15px
  body, Big Shoulders titles) until its phase. The kit's own components already use 13px text for buttons and 12px
  for chips.
  The fifth approved exception of the old list, and the only density one left: the presentation mode of the desktop
  review (`.dk-present`, in `desktop/renderer/src/sections/adr/Review.jsx`; `P` enters it, `Esc` leaves), made for a
  screen shared in a meeting. While it is on, the review takes a larger type scale, all from the theme's tokens: a
  decision point's question at `--text-display-md`, a part's heading at `--text-h1`, its text at `--text-h3`, the
  options at `--text-h2`, the meta at `--text-body`. Nowhere else, and never outside presentation mode.
- **Icons**: `lucide-react` through `Icon` and `ICONS` (`.camarones/ui/src/icons.jsx`): one icon per concept in both
  apps, 16px (14px in chips), stroke 1.5, `currentColor`, `aria-hidden` beside a word. An icon alone is a button with
  a label (`Icon`'s `label`) and a `Hint`. A new concept adds one entry to `ICONS`; never draw inline SVG for an
  icon. The old rule (no icon system, with seven approved exceptions) is gone: the five
  inline-SVG ones (the start screen, the first-run wizard, the freshness icons, the Libraries tick, the Docs place's
  icons) are no longer exceptions: new work uses `ICONS`, and each screen swaps its drawing when it is
  redesigned. The desktop app still has its own hand-drawn set (`desktop/renderer/src/icons.jsx`: its own `Icon`,
  twelve shapes, stroke 1.6). It is one more old drawing that goes screen by screen; new work imports the kit's
  `Icon`. The other two stay as they were: the shrimp (`Shrimp`, the favicon's own markup, never a
  second drawing; it moves with `transform` and `opacity` only and stands still under `prefers-reduced-motion`) and
  the skills' emoji in Settings › Skills (`lib/skills_catalog.yaml`, beside the skill's name, never in place of a
  word).

## House rules for every screen

Colour: grey and one data hue (`--series`, violet) for what is fine; amber only for what needs the person; red only
for what is broken or dangerous; green only for a confirmed-good chip and check marks. A state colour always sits
beside its word or icon. Primary is the ink; the focus ring and selection are `--color-acento-texto`. Motion is
`transform` and `opacity` only, with the theme's easings, and nothing under `prefers-reduced-motion`. One animation
still breaks that rule today: the desktop Libraries scan's tick (`dk-tick-draw` in `desktop/renderer/src/app.css`),
whose check draws itself with `stroke-dashoffset`; it rests drawn, stands still under `prefers-reduced-motion`, and
goes when that screen is redesigned.

1. **First glance**: design what is read in three seconds without hovering.
2. **Monitor**: overview, what needs attention, a closer look, act. The action is one click from the problem.
3. **Quiet**: if everything is flagged, nothing is.
4. **Wordless**: names, numbers, units, one- or two-word states and button verbs on screen; explanations in a `Hint`.
5. **Honest**: the same number everywhere; an estimate says "Estimated"; no data is `—`, never a fake 0 or 0 %; a
   tiny base never shouts.
6. **Say it once**: a fact has one home. Another screen shows it as a figure that links there, never as a second
   row with its own action.

**The page pattern** (every place's first view and every view that monitors something), in this order:

1. Header row: the title (20px), a state chip when something needs attention, on the right what dates the data and
   the page's one or two actions; a `⋯` menu holds "All commands".
2. Figures strip: three to six figures in one card divided by hairlines. Each: a label with a small monochrome icon,
   the value (28px), one baseline (a part of a total, a change against the last check, or a one-word state), a link
   to the window that owns it and its explanation in a `Hint`.
3. Needs attention: a card of rows, worst first. A row: severity icon, a noun phrase with its number, one muted line
   of where, and one button that fixes it or opens where it is fixed. Nothing to attend: one calm row ("Nothing
   pending"); never checked: the step that checks, not good news.
4. Detail: tables, lists, boards. A row with a control opens it in a side panel over the page, not inline.

Monitoring pages grow with the window (content up to 1640px); forms and settings cap at 720–1180px; reading pages
keep 720px of text.

**Where words go.** On screen: names, numbers, units, states of one or two words, verbs that say what happens
("Install", "Repair", "Confirm"), column headers, legends. In a `Hint`: what a figure means, why something is
disabled, what a state implies. A `Hint` is a tooltip on hover and on keyboard focus, and its text is in the DOM
(`aria-describedby`), so it works without a pointer and in static markup. Still full sentences: empty states (what
will appear here and how to get it), errors (what failed and the button that fixes it; a server rejection shown as
it is), dialogs that ask for a decision, the chat, the Guide. One word per concept in both apps and both languages;
`ui/src/words.js` audits long strings and its list can only shrink.

## Engineering rules

- **Colours come only from tokens** (`tokens.css` and the shadcn variables aliased there). No raw colour in a view
  and no `dark:` utility: the tokens already change with the theme.
- **`data-slot`**: every part built on utilities (shadcn's components in `ui/src/components/ui/`) carries
  `data-slot`; the `cu-*` components (`Button`, `Card`, `Chip`, `Aviso`, `Field`, `Breadcrumbs`…) never do. The
  scoped reset reaches parts through that attribute, so adding it to a `cu-*` part changes how it looks. shadcn's
  `…Trigger` passes its `data-slot` to its child under `asChild`, and the reset then strips a `cu-*` child. `Hint`
  uses Radix's own trigger, which carries none: a `cu-*` part gets nothing and a shadcn part keeps its own.
- **Legacy CSS lives in the `legacy` cascade layer until phase 4.** Both apps import `@camaron/ui/tailwind.css`
  first (it fixes the order `theme, legacy, base, components, utilities`) and every old sheet, the libraries' own
  (xyflow, xterm) included, with `layer(legacy)`. A legacy keyframe or class name never shares a name with Tailwind's
  or `tw-animate-css`'s (`spin`, `pulse`, `enter`, `grid`, `table`, `hidden`…): a test guards it. `visible` and
  `invisible` are not available as utilities while xterm's sheet is in the tree; each app's build test is the guard.
  The `cu-*` rules in `ui.css` keep styling the kit's base components; a screen being redesigned uses shadcn's
  components instead.
- **Names**: shadcn's `--accent` is its soft hover fill; the kit's high-contrast ink is `--color-primario` (the text
  on it, `--color-sobre-primario`).
