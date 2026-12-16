# Understood at a glance: the app and the portal on shadcn — design

The user's request (2026-11-23), in short: redesign the UI and the UX so they are much better and can be understood
without anyone explaining them, and make them pretty. Use the dashboard-design skill
(github.com/abdiraimov-otabek/dashboard-design-skill) and the shadcn/ui library. Asked where the app loses them, they
named **Quality, Docs and Board** in the desktop app, and said the portal has "things I still don't understand" (not
specified).

Mockups the user saw and answered "yes, go on" to (private canvas, six screens: app Quality, Docs, Board and Flow;
portal home and a doc page): https://claude.ai/artifact/8x2rEWTse2DjN24eRpiw4c. The figures on it are sample data.
Where this document and the canvas disagree, this document wins; the canvas shows look and layout.

This builds on the four-places redesign of 2026-11-18 (`2026-11-18-app-redesign-design.md`). That one fixed **where**
things are; this one fixes **how each screen reads and looks**. Its places, addresses and "one window per fact" rule
stay.

**Status (2026-12-14).** Phase 0 is in `main` since 2026-12-04 (`ace97895`), and CI passed there on all three
systems. No screen has changed its structure yet. §9 gives each phase's state and what is pending. On 2026-12-04 the
Plan view left this design: the plan becomes steps with Copy prompt on the Summary
(`2026-12-04-plan-as-steps-design.md`).

## 1. Intent

### 1.1 What is wrong today (seen on real screenshots of every screen, sandbox with Spring PetClinic)

- **Screens explain themselves with sentences.** The desktop app has about 1,400 strings per language and about 290 of
  them are sentences of eight words or more. Quality's verdict is a paragraph; each health row carries a sentence that
  says what its number means; the Board opens with a line of keyboard instructions; the portal's home tiles each carry
  a sentence. The app needs a 714-line guide and a tour.
- **Quality** shows the same three areas twice (three tiles, then three tabs with the same names), inside a place that
  already has tabs; every tile is flagged, so nothing stands out; controls open inline under their row.
- **Docs** does not show what documentation exists: it is four buttons that leave for the browser, a build card and
  half an empty screen.
- **Board** has six narrow columns whose titles wrap to five lines, no visual difference between an epic, a story and
  a bug, no sign of which task belongs to which story, and a Blocked column that looks like the others.
- **The portal** stacks three levels in one left column (Home and seven zones, their views, then the page tree with an audience
  switch), and repeats machine topics the app owns (plan, quality, CI).
- **The look is flat**: no icons (text glyphs only), 3–6 px corners, one weight of grey, a display face on every title.

### 1.2 What this redesign does

Every screen answers **one question at first glance**, shows **what needs the person** where it happens with **the
button that fixes it beside it**, and says the rest with shapes, numbers and one- or two-word labels. Explanations move
to tooltips, empty states, errors and the Guide. The components come from shadcn/ui on Camarón's own colours.

**Done when:**

1. Each screen of §5 and §6 answers its question above the fold at 1440 × 900, and its sentence count outside
   tooltips, empty states, errors, dialogs that ask for a decision and the Guide is zero (§8.3 enforces it).
2. A problem anywhere shows as a count beside its place in the sidebar, and on that place as a row of "Needs
   attention" with its action. One root cause is one row, in one place.
3. Quality, Docs, Board, Flow and the portal's home and doc page follow the canvas.
4. The shared kit's components are shadcn's; the hand-written `cu-*`, `dk-*` and portal element rules are gone, except
   the few this document keeps (§7.4).
5. A number shown in two places is the same number (§8.2 tests it).
6. Every address, `g` shortcut, tour and guide marker keeps working; es and en; macOS, Windows and Linux; both themes
   keep 4.5:1 for text.

**Anti-goals — a failure even if it works:**

- an explanation that can only be reached by hovering (no keyboard path, nothing for a screen reader);
- two numbers for one fact, or an estimate not marked as one;
- good news on missing data ("nothing to attend" when nothing was ever checked);
- a control the app has today that can no longer be reached;
- a number that needs an AI model to exist;
- a request to a third party from either app (fonts, CDN, icon host): everything is bundled;
- a build step on a user's machine: both builds stay committed, users never run npm;
- two design systems living side by side after the last phase;
- colour as the only carrier of a state.

**Non-goals:** new features (Quality › Secrets and the Interviews panel stay the earlier spec's phases 3 and 4, and
take this design when they land); CLI commands, zones and `--json`; addresses; what any button runs; the LikeC4
explorer, the code graph and xterm internals; the first-run wizard's steps and logic.

### 1.3 Decisions taken with the user

| Question | Decision |
|---|---|
| Where the app loses them | Quality, Docs, Board; and the portal, unspecified |
| Tools | The dashboard-design skill's rules and shadcn/ui |
| Direction | The canvas: sidebar with icons and counts, figures → needs attention → detail, no sentences, shadcn on Camarón's colours. Answered "yes, go on" (2026-11-23) |
| How to build | Left to me; my pick is §3's B |
| This document | **Approved 2026-11-23**, after the builder check and the corrections of §11 |
| Timing against the 2026-11-17 freeze | **Phases 0–2 start now** (foundation, shell, and Quality, Docs, Board); phases 3–4 wait until P2 (`camaron change`) is done; the core goes first when both compete for a session |
| The Plan view (2026-12-04) | **It goes.** The plan becomes optional steps with Copy prompt, and Camarón stops launching agents for it (`2026-12-04-plan-as-steps-design.md`). Phase 1 drops the view; phase 2 turns the Summary's Next step card into the step list |

## 2. Constraints

- **AGENTS.md** in full: three OS, TDD, 3.x/4.x projects open without a manual step, es + en strings, README and
  guides move with the code, conventional commits, no AI co-author.
- **The feature freeze of 2026-11-17** (`2026-11-17-core-turning-point-design.md`, decision D1): while the core's
  four promises are finished, the portal, the desktop app and the board get bug fixes only, and the core goes first
  when both compete for a session. The four-places redesign of 2026-11-18 was already an exception the user asked
  for; this is a second one, asked for on 2026-11-23. It adds no feature (§1.2) and its timing is the user's (§11).
- **No project file changes shape.** This is UI only, plus two read-only server reads (§7.5).
- **Builds are committed** (`portal/app-build`, `desktop/renderer-build`). CI rebuilds both on `ubuntu-latest` only
  and fails when the committed build differs (the three-OS matrix covers pytest and the main-process tests). So a
  build made on a developer's machine has to equal Linux CI's, with Tailwind in the pipeline too.
- **The portal is also exported as a static site** (`export_site`) and deployed on internal networks: no live view in
  static mode, no third-party request.
- **Tests render with `renderToStaticMarkup`** in a node environment: what a closed dialog, sheet or tooltip holds is
  not in that markup.
- **The window has no native title bar**: the header drags the window and leaves room for the system's window
  controls (macOS left, Windows and Linux right); `style.test.js` checks it.
- **The voice** (AGENTS §3): at most one joke per screen, only where the person waits or succeeded; none in errors,
  warnings or decisions.

## 3. Approaches

| | What | Trade-off |
|---|---|---|
| A · Big bang | Replace all CSS and redo both apps on Tailwind + shadcn in one delivery | No mixed state, but weeks with nothing to show; about 2,300 lines of hand-written CSS go at once, under 115 test files; one failure blocks everything |
| **B · In layers (picked)** | Phase 0 puts Tailwind + shadcn into the shared kit and gives the kit's base components the new skin **in place, with the same names, props and markup**, so every screen changes look on day one; each screen takes shadcn's own components when it is redesigned. Then the shell and the page pattern; then Quality, Docs, Board; then the rest of the app; then the portal and the clean-up | Old and new CSS coexist for a few phases (§7.3 says how they are kept apart); each phase ships alone and the three screens the user named come early |
| C · The look without shadcn | Restyle today's CSS (radii, icons), add Radix only for overlays | Least churn, no Tailwind; but it is not what was asked and keeps by hand what shadcn already gives |

Picked: **B**. The user left the how to me after naming the library; B gets a visible change first and never has a
phase that cannot ship.

## 4. Design language

### 4.1 Rules (from the dashboard-design skill, applied to every screen)

- **First glance**: design what is read in three seconds without hovering.
- **Monitor**: overview → what needs attention → closer look → act. The action is one click from the problem.
- **Quiet**: grey and one data hue for what is fine; warm colour only on what needs the person; red only for what is
  broken or dangerous. If everything is flagged, nothing is.
- **Wordless**: names, numbers, units, one- or two-word states and button verbs on screen. Explanations in a `Hint`.
- **Honest**: the same number everywhere; an estimate says "Estimated"; no data is `—`, never a fake 0 or 0 %; a tiny
  base never shouts.
- **Say it once**: a fact has one home (the 2026-11-18 rule). Another screen shows it as a figure that links there,
  never as a second row with its own action.

These rules and §8.4 are this project's complete set, and phase 0 copies them into CAMARON.md. The skill is a
source, not a dependency: where its detail helps, read it at commit `a31edee` (its HEAD on 2026-11-23); this
document wins.

### 4.2 The page pattern

Every place's first view, and every view that monitors something, is built in this order:

1. **Header row**: the title (20 px), a state chip when something needs attention ("3 to attend"), and on the right
   what dates the data ("Checked 4 min ago" with a refresh icon button) and the page's one or two actions. A `⋯` menu
   holds "All commands" (§5.9).
2. **Figures strip**: three to six figures in **one card divided by hairlines**. Each tile: label with a small
   monochrome icon square, the value (28 px), and one baseline (a part of a total as a segmented bar, a change against
   the previous check, or a one-word state). Each tile is a link to the window that owns the figure and carries its
   explanation as a `Hint`.
3. **Needs attention**: a card of rows, worst first. A row is: severity icon square, a noun phrase with its number
   ("8 kit files changed"), one muted line of where and what ("this machine"), and **one button** that fixes it or
   opens where it is fixed. With nothing to attend it is one calm row ("Nothing pending"); with nothing ever checked
   it is the step that checks, not good news.
4. **Detail**: tables, lists, boards. A row that has a control opens it in a **side panel (sheet)** over the page,
   not inline.

Widths: monitoring pages grow with the window (content up to 1640 px, more columns, never a narrow column in white
space); forms and settings cap at 720–1180 px; reading pages keep 720 px of text.

### 4.3 Tokens

`ui/theme/tokens.css` stays the one source of colour, type and shape, with a light and a dark value each, and
`tokens.test.js` keeps checking contrast in both themes. Changes:

- It also defines **shadcn's semantic variables** (`--background`, `--foreground`, `--card`, `--popover`, `--primary`,
  `--primary-foreground`, `--secondary`, `--muted`, `--muted-foreground`, `--accent`, `--destructive`, `--border`,
  `--input`, `--ring`, `--radius`, `--sidebar-*`, `--chart-1…5`) from today's values: canvas `#fafaf7` / `#121211`,
  card `#ffffff` / `#1b1b19`, ink as today, **primary = ink** (black buttons, as today's accent), **ring and selection
  = the violet** `--color-acento-texto`, **data = `--series`** and the ordinal ramp, states = the three `--color-estado-*`.
- **Radii**: cards 12 px, controls 8 px, chips 6 px (`--radius: 0.5rem` and its derived steps). The rule "6 px or
  less" in `tokens.test.js` and CAMARON.md is replaced by these values.
- **Name collision to resolve in phase 0**: the kit's `--color-accent` means "the high-contrast ink"; in a Tailwind 4
  theme `--color-accent` is shadcn's soft hover fill. The kit's token is renamed (its uses move to `--primary`) in the
  same commit that adds Tailwind, so the two never mean different things on one page.
- The aurora colours stay backgrounds only; the home hero's gradient goes (§6.2).

### 4.4 Type, icons, colour, motion

- **Type**: Inter, 14 px base, 13 px in dense tables and second lines, 12–12.5 px labels, 28 px figures, 20 px page
  titles, regular and medium weights, semibold only for titles and figures, tabular figures. **Big Shoulders stays
  for the wordmark** and for the ADR review's presentation mode; it leaves page titles.
- **Icons**: `lucide-react`, 16 px (14 px in chips), stroke 1.5, `currentColor`, `aria-hidden` beside their word; an
  icon alone is a button with an `aria-label` and a tooltip. One icon per concept across both apps (a list in the
  kit, §7.2). The shrimp (favicon markup) and the skills' emoji stay as they are. CAMARON.md's "there is no icon
  system" and its seven exceptions are replaced by this rule.
- **Colour**: one data hue (violet) for healthy quantities; its pale step for the "not yet" part (drafts); amber for
  what needs the person; red for broken or dangerous; green only for a confirmed-good state chip and check marks.
  Every state has its word or icon. Selection is a soft violet fill with a faint ring, never an underline or a left
  edge. No card has a coloured left border.
- **Marks**: a part of a total is a **segmented bar** (8 px, 2 px gaps, 4 px ends); a measure against a target is a
  **bullet** (bar plus a target tick); progress through a count is a **tick bar**; history is a sparkline with too
  little data saying so. The chart kit of the earlier spec (`Sparkline`, `Bars`, `SegBar`, `HBars`) is kept and gains
  `Bullet` and `Ticks`.
- **Motion**: `transform` and `opacity` only, the theme's easings, nothing under `prefers-reduced-motion`.

### 4.5 Words

- **On screen**: names, numbers, units, states of one or two words, button verbs that say what happens ("Install",
  "Repair", "Update", "Confirm"), column headers, legends.
- **In a `Hint`**: what a figure means, why something is disabled, what a state implies. A `Hint` is a tooltip on
  hover **and on keyboard focus**; its text is also in the DOM for assistive technology (`aria-describedby` to a
  visually hidden node), so it is reachable without a pointer and present in static markup.
- **Still sentences**: empty states (what will appear here and how to get it), errors (what failed and the button
  that fixes it; a server rejection shown as it is), dialogs that ask for a decision (uninstall, wipe, switch
  project with live sessions, commit on main), the chat, and the Guide.
- **One word per concept** in both apps and both languages; the kit keeps the list (`ui/i18n`), and §5.4 renames the
  one clash found (the Plan's "Board" view).
- **Unit titles** from `units.yaml` are sentences ("Environment ready (tools, repos, agent wiring)"). Each unit type
  gains a short title (`short`, `short_es`, additive kit data); screens show the short one and the full one in the
  `Hint`. A unit from an older plan or a plugin without one shows its full title.

## 5. The desktop app

### 5.1 Shell

| Part | Today | New |
|---|---|---|
| Projects | A rail of initials at the far left | A **project switcher** at the top of the sidebar: the shrimp mark, the project's name, its repo count; opens a menu with this machine's projects and "Add a project" (the hub). Same data and rules as the rail: a project whose folder is gone is not listed; switching with live sessions asks first |
| Navigation | Place names; the views of a place as tabs under its title | The **sidebar** lists the four places with an icon each; the current place opens to show its views **nested under it**. Pages have no tab row for views |
| What needs you | A warning card on the Summary | A **count** beside each place: the number of rows in that place's "Needs attention" (red when one is broken, amber otherwise, nothing at zero) |
| This app | Settings, Guide, Kit dev under a label | Same, at the bottom, with icons; Settings opens to its six views |
| Jobs | A bar across the bottom and a status bar | **Activity** at the foot of the sidebar: a dot and one line ("Nothing running" / the first running job, "+N"); it opens a sheet with the running jobs, the last six, their output and Stop. A job that ends raises a toast. The kit's version moves to Settings › Kit and to Activity's `Hint` |
| Header | Brand, breadcrumbs, View portal, search, `⋯` | Breadcrumbs, search (`⌘K` / `Ctrl K`), **Portal ↗**, `⋯` (the app menu, unchanged). The header is still the window's title bar |

- Flow nests one view, Summary: the Plan view goes (plan-as-steps spec §6.3), and `#/flow/plan` lands on the Summary.
- Under about 1000 px the sidebar collapses to icons with tooltips; the counts stay as dots.
- The `g` shortcuts and their aliases are unchanged; a place's tooltip shows its letters.
- Tour targets keep their names where the element survives (`nav-<place>`, `find`, `portal`, `menu`); `rail` now
  names the switcher. The once-per-machine tour offer stops being a banner on the Summary: it is a dismissible
  popover on Guide in the sidebar.
- The window controls keep their room: the sidebar's top and the header's ends take the same
  `env(titlebar-area-*)` insets the header takes today.

### 5.2 What counts as "needs attention"

One pure function per place returns its rows; the list and the sidebar count both use it, so they cannot disagree.

| Place | A row for |
|---|---|
| Flow | each unit waiting for the person's approval; each blocked unit |
| Board | the cards in Blocked (one row with their count) |
| Quality | each health row whose state is warn or bad **and whose home is Quality**: a tool missing, kit files changed, vulnerable libraries (one row per repo that has critical or high ones), a failed quality gate, control questions failing; and, once a secrets report exists (the earlier spec's phase 3), secrets found or never scanned. A missing tool and the check it disables are one row |
| Docs | drafts, and pages edited after a person confirmed them, waiting for review (trust); pages whose cited code changed or is gone (freshness `suspect` or `stale`); each wiki that is stale or whose last run failed; the C4 explorer stale or never built once there is a model; a clash with the team's repo |

Docs facts the health snapshot also knows (stale pages, pages to review) show in Quality as a figure that links to
Docs, not as a row. The health rows carry no home today: a small pure table in the kit's `health.js` gives each row
id its home place (the docs' freshness and review rows → Docs; every other row → Quality), tested with the rest.

### 5.3 Flow › Summary — "how is the project going, and what do I do now?"

- **Header**: the project's name; a pill for the team ("Up to date with the team · 3 min ago", or what the catch-up
  left, with its button when it needs one).
- **Next step** card: left, the step (its short title, its id, its position "12 of 17") with **one primary button**
  (Copy prompt for an agent step, the kit's own button for the others; the agent picker and "See the plan" go); right,
  **the plan as one bar split by phase**, each phase's name and "done / total" under it, the current phase in ink.
  The phases are the plan's own (`phase` 0–7 of `units.yaml`, what the Plan's Phases view groups by). Today they
  only have numbers ("Phase 3"); they gain names, kept with the kit's strings in es and en and used by the Plan's
  Phases view too: 0 Prepare, 1 Discover, 2 Interview, 3 Repos, 4 Architecture and domain, 5 Flows, 6 Translate,
  7 Deliver. A phase with no unit in this plan is not drawn. The canvas shows five invented names; this list wins.
- **Figures**: To review (drafts) · Steps (ready, in progress) · Quality (to attend) · Board (in progress,
  blocked). Each links to its place.
- **Repos**: one card per repo — name, stack as one muted line, state chip; three small figures divided by hairlines
  (coverage as a plain 0–100 bar, `—` when the repo has no report; vulnerabilities as a severity bar; docs up to
  date as a segmented bar); a foot line with the
  wiki's state, branch and last commit. The card opens the repo's page.
- The first-run notice stays (it is a decision the person left half-way), as one row above the Next step card.

### 5.4 Flow › Plan and a repo's page

- **The Plan view goes** (2026-12-04, plan-as-steps spec §6.3). Its parts move in phase 1: Cost becomes a Summary
  figure, "Keep it up to date" becomes "Copy prompt: update the docs" in the Next step card's menu, and "Start the
  documentation again" goes to the `⋯` menu as two destructive entries with today's preview and dialog. Phase 2 turns
  the Next step card into the step list, with the module chips above it.
- **A repo's page** keeps its bento and its links. Fixes: the stack is one row of compact pills that never break a
  word; the sentence under it becomes the header's `Hint`; tiles in one row hold similar amounts (Activity and
  Libraries share a row at equal height; an empty tile says what will appear and how); "0 points in 2 readings" is a
  grey "no change".

### 5.5 Board — "what work is there, who has it, what is stuck?"

- **Header**: "Board", "1 blocked" chip when there is one, the filters as menus (Repo, Type; `?repo=` keeps working
  and shows in the Repo menu), and **Add** with its menu (Story → the portal's Stories; the other types → the form).
  The keyboard line goes into the `Hint` of the header and into each card's accessible description; the keys do not
  change.
- **Columns**: Backlog, Ready, In progress, In review as full columns with a count; **Blocked** tinted amber with its
  name in amber; **Done folded** to a rail with a check and its count, opening on click or when a card is dragged
  over it. An empty column shows a dashed "Drop here". The file statuses and their order are untouched.
- **Card**: first line the type's icon and name with the id, and the priority only when it is P0 (red) or P1 (amber);
  the title in up to three lines; for an epic or a story, a tick bar and "done / total" of its children; a foot line
  with repo chips, the parent ("↳ WI-9") for a child, a "waits for WI-30" amber chip when other cards gate it, and
  the assignee's initials.
- A picked card is a soft violet fill with a ring and opens its panel as a sheet (today's content: the story's
  tasks, add a task, delete).

### 5.6 Quality — "is the project healthy, and what do I fix first?"

Views: Health · SonarQube · Libraries (· Secrets when it lands), nested in the sidebar.

- **Health** (`#/quality`), replacing the paragraph, the three tiles and the three tabs:
  - Header: "Quality", "3 to attend", "Checked 4 min ago", refresh.
  - Figures: **Repos healthy** (n of total, segmented by state) · **Vulnerabilities** (count; the worst severity as a
    chip; `—` and "not scanned" before the first scan) · **Docs up to date** (n of total, segmented; links to Docs) ·
    **This machine** (checks passing of total) · and **Secrets** (count) once a secrets report exists: the health
    snapshot holds no secrets fact today, so until the earlier spec's phase 3 lands there is no Secrets figure and
    the live scan stays a control in the Code checks' sheet. The kit has no project-wide coverage and no coverage
    target, so coverage stays per repo.
  - **Needs attention** (§5.2).
  - **Checks**: three rows — This machine, Documentation, Code — each with "passing / total" and a segmented bar.
    The count covers the checks that report a state; one without a state (blocks, A/B, method hooks) is listed in
    the sheet as an action, outside the count.
    A row opens a **sheet** listing that area's checks: the failing ones first with their button, then "Fine · n" as
    quiet rows. A check with a control of its own opens it inside the same sheet, with a way back. These are
    today's ten controls (`BOARD_ACTIONS` in `quality.js`: requirements and tools, kit files, freshness, control
    questions, context budget, blocks, A/B, the secret scan, method hooks, the libraries' summary), moved, not
    changed. When the earlier spec's phases turn the secret scan and the libraries' summary into links to their own
    views, their rows become links here too.
  - **Repos** table: repo with its stack, state chip, SonarQube (gate, or the "Estimated" chip with "Connect"),
    coverage as a plain 0–100 bar (`—` without a report), vulnerabilities as a severity bar and a count, docs up to
    date (the pages that cite the repo: these need not add up to the project's figure); the row opens the repo's
    page.
  - "See the KPIs" (the portal) moves to the `⋯` menu.
- **SonarQube** and **Libraries** keep their content on the kit's table, chips and sheets; the update flow's panel is
  a sheet.

### 5.7 Docs — "what documentation do I have, can I trust it, what is missing?"

Views: Summary (today's Read) · Wikis · Decisions · Interviews.

- **Header** on every view: "Docs", the "to attend" chip, the **team** as a pill ("Team · 2 not shared", "Up to date
  with the team", "Not shared with a team yet") with **Share** beside it and, in a popover, the repo's URL with Save
  and "Open a terminal here" on a clash (today's team strip, same calls); **Read in the portal ↗** as the primary
  button.
- **Summary**:
  - Figures: Pages (notes excluded, here and everywhere) · Confirmed (n of total; segmented by **trust**: confirmed,
    draft, and to reconfirm — a page edited after a person confirmed it) · Up to date (n of total; segmented by
    **freshness**: `fresh`; changed — the cited code changed or is gone, `suspect` or `stale`; and unchecked — a
    page with no sources, drawn grey and never counted as up to date) · Wikis (up to date of total) · C4 map (state,
    when built). Trust and freshness are two facts: every table, tree mark and hint keeps them apart.
  - **Documentation**: a table with one row per section of the docs (the portal's own sections) — pages, a trust bar
    (confirmed / draft / to reconfirm), up to date "n / total" flagged amber when below total, and a button that
    opens the section in the portal. Notes (`space: notes`) are not a row.
  - **Wikis**: one row per repo — pages, when written, state chip, **one** action (Generate, Update, Expand, Retry)
    and View.
  - **Needs attention** (§5.2), **Ask your docs** (the field, the agent and model as a chip, "n unanswered
    questions" as a link; the chat opens docked as today), and **C4 map** (state, Rebuild, Open).
- **Wikis**: the same rows as cards with the graph's build under each; the notices of today (not cloned, no engine,
  another wiki running) become the disabled button's `Hint` plus one page-level note when nothing can run.
- **Decisions**: the list as a table (id, title, status chip, repos, date) with New and Candidates in the header; an
  ADR's review, evidence and presentation mode keep their structure on the kit's components.
- **Interviews**: the choice of mode is two selectable cards (icon, name, three words); the paragraphs go to each
  card's `Hint`. The round and its steps follow the pattern when the earlier spec's phase 4 builds them.

### 5.8 Settings, Guide, Kit dev, Start, Hub, palette

- **Settings**: its six views nested in the sidebar; each view a column of cards capped at 720–1180 px; a card is a
  title and its controls, with the sentence under the title moved to a `Hint`. "Guide and tour" leaves General (both
  are in the sidebar). Kit: version, update, repair, and a separate danger zone for uninstall with today's preview.
- **Guide**: the one place made of sentences; it takes the portal's reading layout (720 px text, outline on the
  right).
- **Kit dev**, **the first-run wizard** and **the hub**: same content and steps on the kit's components (a stepper
  for the wizard, two option cards and a recent list for the hub); helper paragraphs become hints, decisions keep
  their words.
- **Palette**: shadcn's dialog and list styling over today's `palette.js` (its accent-insensitive, all-words search
  and its tests stay; the library's own filtering is not used).

### 5.9 "All commands"

The fold at the bottom of each place goes. The same list and forms (`Commands`) open as a sheet from the header's
`⋯` › "All commands", and the palette keeps listing every command. No command loses its form.

## 6. The portal

### 6.1 Navigation

Home and the seven zones in the left column become **Home and five tabs in the top bar**, beside the wordmark; the
left column is then only the content of the current tab.

| Tab | Holds (addresses unchanged) | Left column |
|---|---|---|
| Home | `#/` | none |
| Documentation | pages (`#/docs…`) | audience switch, New page, the page tree by section with a count each; a draft, a page to reconfirm and a page whose code changed each marked in the tree |
| Architecture | C4 model, code graph, data | the views of each |
| Wikis | `#/wikis`, `#/wiki/…` | repos and their pages |
| Work | Board, Stories, Review queue, Interview | those four |
| Status | Health, Libraries, KPIs, CI, Pipeline, Team sync | those six |

- A tab with no view in the current mode (the static export has no live views) is not drawn, as zones are today.
- The old zone covers (`#/plan`, `#/quality`, `#/arch`) redirect to the first view of the tab that now holds them;
  `locate()` and `crumbs()` follow the new grouping; every view address keeps working.
- Top bar, right: search, the language menu, the theme button. The trust pills leave the bar: trust is the Home's
  card and each page's chip.
- The Interview view lives under Work because the team answers there; the rest of the plan is Status.
- **Documentation's cover** (`#/docs`, "Portada de Docs") stays the tab's landing: the project's one line and the
  sections as the app's Docs table shows them (the same kit component, read-only: pages, trust bar, up to date),
  replacing today's cards with a sentence each. The C4 diagram embedded under it goes: the map is on Home and in
  Architecture, and today that embed is drawn over the sidebar.

### 6.2 Home — "what is this system, and where do I start?"

- The project's name, its one-line description (the `description` of `index.md`), and **one field to ask or search**
  with three suggested entries taken from the docs' own titles.
- **Trust** card: one segmented bar and its legend (confirmed, drafts, to reconfirm) with the definitions in the
  `Hint`; it opens the review queue.
- **Start here**: three cards — **System map** (the C4 model's people, containers and stores as a small top-down
  drawing made of boxes, opening the C4 view), **Flows** (the first pages of the flows section with their trust
  mark), **Decisions** (the latest ADRs with their number).
- **Recent changes** and **Repos** (name, stack, wiki pages).
- Then the body of `index.md` ("The system"), as today.
- The four figure tiles with their sentences go (the trust card replaces three of them; pending feedback is a row of
  the Review queue). The aurora gradient behind the hero goes: a flat page with one field reads faster.
- A project with nothing documented keeps today's first-look screen.

### 6.3 A page

- Breadcrumbs, the title, then **one row**: the trust chip (Confirmed with who and when; Draft; To reconfirm — each
  with its definition in the `Hint`), the sources' freshness chip, the date, and on the right Ask for a change, Edit,
  and **Confirm** as the primary button on a draft.
- The two banners (no translation yet; AI draft not confirmed) go: the chip says Draft, and a page shown in another
  language than asked carries a small "English" chip beside the title whose `Hint` says why.
- TL;DR as a soft violet block; the text at 720 px.
- Right column: the outline, **Sources** (each file with its freshness mark, opening in the chosen editor) and
  Related.

### 6.4 The other views

Board and Stories use the Board's card and columns (one component in the kit); a session that cannot write shows a
"Read only" chip in the header whose `Hint` says where to write, instead of a notice band, and the four filter
selects become the header's menus. Health is the kit's shared board in
its read-only form: figures, the repos table and the checks, with "in the app" where an action belongs to the
desktop. The C4 view, code graph, data, libraries, KPIs, CI, pipeline, review queue, interview and sync keep what
they show on the kit's page header, tables, chips and sheets, with their helper sentences moved to hints. The
pipeline graph opens fitted to its units at a readable size.

### 6.5 Defects seen on the captures

Found while capturing all 144 screens of the app and the portal in a sandbox (2026-11-23). Each is fixed in the
phase that redesigns its screen, with a test where one can be written.

| Where | What is seen |
|---|---|
| Portal `#/docs` | The embedded C4 diagram starts 80 px inside the sidebar and covers it |
| App Board and Plan, a card open | The detail panel squeezes the columns to about 130 px: headers wrap, the sixth column is cut, titles break mid-word. The sheet of §4.2 lies over the page instead |
| App Board | Type and priority chips wrap to a second row on most cards; a path breaks mid-word |
| App Plan › Phases | Seven lanes scroll sideways inside the page and the last is cut at the edge |
| App Plan › Canvas, portal Pipeline | Nodes of about 105 × 30 px in a mostly empty canvas, below the fold: they open fitted to the units at a readable size |
| App Plan › Options | Fields labelled with CLI flags (`--per-runner`, `--max-units`): they get words, the flag goes to the `Hint` |
| App repo page | Stack tiles break words ("PostgreSQ / L"); the Activity and Libraries tiles are empty beside full ones |
| Spanish UI | Raw English or ids: job labels ("interview mode live"), the wizard's tool descriptions, skill descriptions with a literal `{{PROJECT_NAME}}`, one line of the portal's Interview |
| Portal search | Results show raw Markdown |
| Hub (860 × 640) | The second recent project is below the fold |

## 7. Engineering

### 7.1 Stack

Pinned exactly, in both apps' `package.json` (a version at least as new as these when work starts):

| Package | Version | Licence | For |
|---|---|---|---|
| `tailwindcss`, `@tailwindcss/vite` | 4.3.5 | MIT | utilities; the plugin supports Vite 8 |
| `radix-ui` | 1.8.1 | MIT | shadcn's primitives (React 19) |
| `lucide-react` | 1.78.0 | ISC | icons |
| `class-variance-authority`, `clsx`, `tailwind-merge` | 0.7.1, 2.1.1, 3.7.1 | Apache-2.0, MIT, MIT | shadcn's `cn` and variants |
| `tw-animate-css` | 1.4.0 | MIT | shadcn's enter and exit animations |

The `shadcn` CLI (4.23.0) only copies component source into the repo; it is not a dependency. Checked against
AGENTS §2.4: real value and no overlap (it replaces hand-written CSS and seven one-off icon exceptions); installs
with npm on the three OS and only in the kit repo and CI; the base lands in one session (phase 0); everything is
bundled, nothing leaves the machine, licences allow internal use.

### 7.2 Where the code lives

- `.camarones/ui/components.json` (JavaScript, `tsx: false`, CSS variables on) and the components in
  `.camarones/ui/src/components/ui/*.jsx`; `ui/src/lib/utils.js` (`cn`); `ui/src/tailwind.css` (the Tailwind import,
  the theme mapping onto `tokens.css`, and the kit's own `@source` line). Each app's root is found by Tailwind's
  automatic detection. No test file is scanned: the kit's are left out in `tailwind.css`, an app's in its `index.css`.
- The kit has no `package.json`: its imports resolve from the app that builds, so the new packages join
  `uiResolve.dedupe` in `ui/vite.js` and both apps' dependencies.
- Kit-level patterns on top of shadcn, in `ui/src`: `PageHeader`, `Figures` / `Figure`, `AttentionList`,
  `StatusChip`, `Hint`, `SegBar`, `Bullet`, `Ticks`, `DataTable`, `SidePanel`, and `icons.js` (the one icon per
  concept).
- **The kit's existing components keep their names, props and markup** (`Button`, `Card`, `Chip`, `Aviso`,
  `EmptyState`, `Skeleton`, `Field`, `Breadcrumbs`, `Keys`, `TrustPill`, `Brand`, `Thinking`, `SkipLink`). Phase 0
  restyles them in place (§7.3), so screens not yet redesigned take the new look without moving; a redesigned
  screen uses shadcn's components instead, and the `cu-*` ones go with the last legacy screen.

### 7.3 Old and new CSS side by side

- Tailwind's utilities sit in a cascade layer; today's CSS is unlayered and would win over them. Phase 0 puts the
  legacy sheets (`ui.css`, `app.css`, the portal's four) into a named layer **below** Tailwind's, so a migrated
  component's classes win and an untouched screen is unchanged.
- Tailwind's global reset (preflight) is **not** taken while legacy CSS exists: it would change every untouched
  screen that leans on browser defaults (margins, heading sizes, list marks). Until phase 4 a reset scoped to the
  kit's own parts stands in for it (every part of a kit component carries `data-slot`), in a layer above the legacy
  one, so the portal's element rules (`button`, `a`, `input`, `select`: every bare button is a black pill today) do
  not reach kit parts. Phase 4 deletes the legacy sheets and takes the global reset.
- Third-party sheets (xyflow, xterm) go into the **same** `legacy` layer, in the order they load today: inside one
  layer, specificity and order decide exactly as before. A layer of their own below it was tried in phase 0 and
  broke the portal (its element rule for `button` then beat xyflow's class rules, and the canvas's handles lost
  their pointer events). The layer order is `theme, legacy, base, components, utilities`.
- Keyframe names are global, and Tailwind's (`spin`, `ping`, `pulse`, `bounce`) and `tw-animate-css`'s (`enter`,
  `exit`, `accordion-*`, `collapsible-*`, `caret-blink`) win over a layered sheet's: a legacy keyframe with one of
  those names is renamed (the portal's `enter` and `pulse` become `pt-enter` and `pt-pulse`) and a test keeps the
  names apart.
- Tailwind generates a utility for any bare word in the sources that is a utility's name (`grid`, `table`,
  `hidden`, `outline`, `running`…), above the legacy layer. The word-list tests keep the kit's and the apps' own
  class names away from those words, but they do not read vendor sheets.
- So each app's style test also reads its committed build by layer (`ui/src/csslayers.js`). A class may be in both
  `utilities` and `legacy` only if a short list names it, with its reason. `visible` and `invisible` are xterm's
  scrollbar classes, so `tailwind.css` stops them with `@source not inline`.
- That test also checks the layer order and that the CSS asks nothing of another host. No utility may be there
  only because a test or the other app names it.
- The kit's thirteen base components stay styled by their `cu-*` rules in `ui.css` (inside the `legacy` layer,
  before the apps' sheets, as today) until phase 4, and carry no `data-slot`, so the scoped reset never reaches
  them. Phase 0 rewrites those rules to the new look. They are not rebuilt on utilities while legacy screens use
  them: the apps restyle them from their own sheets (31 rules on `cu-*` classes, their own classes on cards and
  buttons, 168 test assertions on the markup), and a utility would beat every one of those overrides. A
  redesigned screen uses shadcn's components from `components/ui/` instead.
- A phase deletes the legacy rules of the screens it redesigns. After phase 4 what remains by hand is: `tokens.css`,
  the title-bar drag rules, the Markdown renderer's reading styles (`content/doc.js` output), the xterm and canvas
  rules, the ADR presentation mode's scale, and the shrimp's animation.

### 7.4 Compatibility

- No address, hash, `g` letter, command, flag, file or frontmatter field changes. `places.json` keeps its views; the
  Plan view's rename is a label.
- `localStorage` keys the redesign stops using (the health board's tab) are simply ignored.
- The guides' `go:`, `tour:` and `cmd:` markers keep resolving (`tests/test_guide.py`); the tours' strings are
  rewritten for what moved, keyed as today.
- The static export keeps working from `app-build` with no live view and no network.

### 7.5 Server

Two read-only additions, static, no model, behind the app token:

- **`GET app/attention`**: per place, the rows of §5.2 that the server can know without building anything — from
  the cached health snapshot, the docs index and status rows, the wikis' state, the board and the plan. The sidebar
  reads it on open and when a job ends. The same pure rules run in the renderer on the place's own data, and a test
  feeds both the same fixture.
- **Freshness in the docs index**: each row of `tree` gains the page's freshness state from the status rows the kit
  already keeps (`.status.json`), so the Docs table and the portal's tree can mark a page whose code changed without
  one request per page.

The portal's System map and Recent changes need, without a token and in the static export: the C4 model's people,
containers, stores and relations as plain data, and a last-changed date per page. If either cannot be had from what
the index and the export already read, that card is not drawn (the map card then lists the C4 views by name).

## 8. Tests (written first)

### 8.1 Unit and component (Vitest, both apps; the kit's run with the portal's)

- `tokens.test.js`: contrast in both themes for every text and state colour on every surface it sits on; the new
  radii; the shadcn variables exist in both themes.
- Pure rules: `attention()` per place (each row of §5.2, the merged missing-tool row, zero rows, never-checked);
  the figures' selectors; the board card's children count, parent and gate chips; the plan's phase bar; the
  portal's `zonesFor`, `locate`, `crumbs` and redirects for every old address.
- Components with `renderToStaticMarkup`: each redesigned view in empty, loading, failed, tiny and full states.
  What lives in a sheet or a dialog is tested by rendering its content component directly, as today. A `Hint`'s text
  is asserted through its hidden node.
- `style.test.js` (both apps and the kit): no raw colour in CSS, JSX or class names (no `-[#…]`, no `rgb(`); the
  focus ring on everything focusable; 24 px targets on the smallest control variants; the title-bar rules; nothing
  moves under reduced motion.
- `App.test.jsx`, `nav.test.js`, `palette.test.js`, `Tour.test.jsx`, `tour.test.js`: the sidebar, the nested views,
  the counts, the shortcuts and aliases, every tour target present.

### 8.2 Known totals

One fixture per monitoring screen (Flow, Quality, Docs, Board, the portal's home) with its expected figures written
by hand in the test, not computed by the code under test. The tests read what each component renders: a figure's
tile, the attention list's length, the sidebar's count, a table's column sum, and every place a number repeats
(Quality's "Docs up to date" and Docs' own; a repo card and the repos table). A mismatch fails.

### 8.3 Words audit

A test lists every UI string that has eight words or more in either language, per app (about 330 keys in the
desktop app today), against a list that only shrinks (as `tests/architecture/allowlist.yaml` does). Phase 0 writes
the list as it is today; each phase removes the keys of the screens it redesigns. Keys are not renamed: a small map
gives each long key that stays one **kind** from a closed list — hint, empty, error, decision, tour, guide, chat,
status (said once after an action: a toast, a waiting or success line) and aria (text alternatives). After phase 4
every long key has a kind, and a long key without one fails.

### 8.4 Screens

Each phase ends with the skill's screenshot pass on the sandbox (the Electron DevTools recipe for the app, a
headless browser for the portal): 1440 × 900, the widest window, the narrowest the app allows, both themes, a sheet
open, an empty project. The eye must land on the problem, nothing overflows, no half-empty card.

### 8.5 Python

`pytest`, offline: `GET app/attention` and the index's freshness under the router's access rules and from
`make_workspace` fixtures (never-built health, a stale wiki, a blocked card, an approval waiting); `tests/test_guide.py`
with the rewritten guides.

## 9. Phases

| Phase | Ships | Done when | State (2026-12-14) |
|---|---|---|---|
| **0 · Foundation** | Tailwind + shadcn in the kit and both apps; `tokens.css` with shadcn's variables, the new radii and the renamed accent; legacy CSS in its layer; the kit's base components restyled in place (same props and markup); lucide and `icons.js`; `Hint`; CAMARON.md rewritten; the words allowlist | every screen builds and passes with the new skin; both committed builds, made on a developer's machine, equal Linux CI's; no screen's structure changed | Done. In `main` since 2026-12-04; CI passed and the builds equal Linux's. |
| **1 · Shell and pattern** | The app's sidebar, switcher, header and Activity; `PageHeader`, `Figures`, `AttentionList`, `SidePanel`, the marks; `app/attention` and the counts; "All commands" in the `⋯` menu; tours re-targeted; no Plan view, the Next step card copies the prompt, and Cost, Update docs and Reset leave the Plan (§5.4) | every place is reached as before by click, shortcut, palette and tour; the counts match each place's list on the fixtures | Pending. No plan yet. |
| **2 · Quality, Docs, Board** | §5.5, §5.6, §5.7 and the index's freshness; the Summary's step list and module chips (plan-as-steps spec §6.3) | the three screens match the canvas; no control lost; their sentence keys are off the allowlist | Pending. No plan yet. |
| **3 · The rest of the app** | the rest of §5.3, a repo's page (§5.4), §5.8 | every app screen follows §4; every long string of the app has a kind (§8.3) | Pending. Waits for P2. |
| **4 · Portal and clean-up** | §6; the shared board and health in the portal; legacy CSS deleted (§7.3); guides and README final | the portal has five tabs and every old address lands; the static export works offline; every long string of both apps has a kind | Pending. Waits for P2. |

Each phase bumps `VERSIONS["kit"]` once (4.98.0 onward; 4.97.0 is the guardrails', merged 2026-11-23) and updates in the same commits: README (Spanish), the
guides in en and es (`using`, `app`, `portal`, `internals`), the tour's strings, and the tutorial where a screen it
shows changed. The guides get **shorter**: what a screen now says by itself leaves the guide.

**Pending** (2026-12-14). Phase 0 (kit 4.98.0) went into `main` with no pull request, on the user's word. Its four
suites passed on macOS, and both builds rebuilt there equal the committed ones. CAMARON.md's presentation mode is now
"the one approved density exception", and `desktop/renderer/src/Review.test.jsx` matches it.

CI ran on the merge (`ace97895`, 2026-12-04, run 47334413786) and passed:

- the `portal` and `renderer` jobs found the committed builds equal to Linux's, so §10's fallback is not needed;
- pytest and the desktop's tests passed on macOS, Windows and Linux.

Nothing is left to close phase 0.

Not checked in phase 0. Phase 1's first task checks them:

- a `Hint`, or any Radix overlay, in the Electron window (item 1 of the list below);
- the hub window;
- hover and focus states, which the screenshot pass did not capture;
- a `Hint` with a real screen reader (item 2 of the list below).

Phases 1 and 2 each need their own plan in `docs/superpowers/plans/`. Neither is written. Phases 3 and 4 wait for
P2 (`camaron change`), as settled in §11.

**Carried from phase 0's review** (2026-11-30). Phase 1 settles these before a screen leans on the kit:

1. Run a `Hint` in the Electron window before any screen leans on it: on a page, inside a native `<dialog>`, and
   the hub window. The desktop opens modals with `showModal`, and a tooltip portalled to `body` paints under the
   top layer. (The terminal case is dropped: the terminals go in track C3.)
2. An open `Hint` may announce its text twice: Radix adds its own description id beside `Hint`'s.
3. Overlay and on-destructive tokens. With the palette off, `bg-black/50`, `text-white` and `bg-white` compile to
   nothing, and shadcn's dialog, sheet and destructive button use them.
4. A test that every class in `components/ui/` compiles to a rule.
5. The scoped reset lacks `list-style`, `text-decoration`, `[hidden]` and pseudo-elements. A bare `border` on an
   element without `data-slot` draws in `currentColor`.
6. Type-scale tokens for 14, 20 and 28px.
7. Reduced motion reaches `[data-slot]` elements only, and the desktop has no blanket rule. Assert the rule's place
   on the committed build.
8. `components.json`'s aliases are not import aliases. Run the shadcn CLI once in a scratch copy before relying on it.
9. Smaller ones:
   - a DOM test that the tooltip opens on hover and on focus;
   - the class-name guard reads literal `className="…"` only;
   - `audit` does not flag a key that is in both lists, nor a duplicate;
   - a one-command refresh of `words.json`;
   - a cross-reference in DESIGN.md where Big Shoulders is said to carry page titles;
   - the build test counts a marker class as a utility name (`group`, from `group-hover:`), and the portal's legacy
     sheet has `.group`: the first such utility there needs an allow-list entry or a rename;
   - the build test's last check fails for a deliberate `@source inline(…)` safelist, and its message does not say so;
   - Tailwind turns JS identifiers and negations in scanned sources into utilities (`container`, `!paused`). They are
     harmless while no legacy class shares the name.

Phase 4 (the portal) takes one more. A project's doc page keeps the `class` attributes of its raw HTML
(`portal/app/src/content/doc.js`). So a page whose HTML carries a class named like a generated utility (`hidden`,
`container`) now takes that utility's style.

## 10. Calls I made, what is left to the builder, risks

**Calls I made (the user can overrule):** the project switcher instead of the rail; views nested in the sidebar
instead of tabs; counts in the sidebar mean "needs you"; jobs as Activity in the sidebar and no status bar; black
primary, violet for data and selection, amber and red only for problems; 12 / 8 / 6 px radii; Big Shoulders only in
the wordmark; lucide for every icon; Docs' first view named Summary; the Plan's "Board" view renamed "Columns";
Blocked tinted and Done folded on the Board; the portal's five tabs and where each view went (Interview under Work);
the home's gradient removed; the trust pills out of the portal's bar; short unit titles in `units.yaml`; names for
the plan's eight phases; which health rows have their home in Docs; Secrets
listed in Quality's sidebar only once its view exists; the tour offer as a popover.

**Left to the builder:** component boundaries; which shadcn components to add and when; the sheet's drill-in
mechanics; the exact Tailwind theme mapping and layer names; how the sidebar collapses; whether the palette uses
shadcn's command component with filtering off or keeps its own list; the cheapest source for the portal's map data
and page dates; chart details inside the existing kit.

**Risks to check first, in phase 0:**

- A build made on macOS must equal Linux CI's with Tailwind in the pipeline (CI compares on `ubuntu-latest` only).
  If it cannot be made equal, the committed builds are produced by one documented Linux step, and approach B stands.
- Radix overlays inside Electron's frameless window and inside the docked chat and the xterm canvas (focus traps,
  portals, `Escape` going to the agent in a terminal: a terminal that has the keyboard keeps every key, as today).
- The layer order: legacy below Tailwind without changing any untouched screen (a screenshot diff of every screen
  before and after phase 0's CSS move, skin aside).
- The `--color-accent` rename reaches every use in three CSS files and the tests that name it.

State on 2026-12-14: the rename is done, and a build made on macOS equals Linux CI's. The layer order passed the
screenshot pass, except what §9 lists as not checked. The Radix overlays in Electron are pending (§9).

## 11. Corrections after the builder check (2026-11-23)

A fresh reader checked this document against the repo. Each correction below is now folded into its section above
and into the canvas; the list stays as the record of what changed and why.

- **Canvas colour**: stays `#fafaf7` / `#121211` as in `tokens.css` and `desktop/lib/core.cjs`. §4.3's `#f7f7f4` /
  `#111110` were the mockup's, not a change.
- **CI**: the committed builds are compared on `ubuntu-latest` only (the three-OS matrix covers pytest and the
  main-process tests). The requirement is what holds today: a build made on a developer's machine equals Linux CI's.
  Phase 0 proves that with Tailwind in the pipeline from macOS. If it cannot be made equal, the committed build is
  produced by one documented Linux step and approach B stands (my call).
- **Trust and freshness are two facts.** `needs-reconfirm` is trust: the page was edited after a person confirmed it
  (`trust_levels.py`). Code that changed is freshness: `suspect` or `stale` (`harness/freshness.py`); a page with no
  sources is `unverified`. "Up to date" counts only `fresh` pages over all pages (notes excluded); `unverified` is a
  grey "unchecked" part of the bar, never counted as good; the attention row is for `suspect` and `stale`. The tree
  and the tables mark both facts separately, and the hints say each one's own meaning. §7.5's index field is the
  freshness state.
- **Secrets has no data yet**: the health snapshot holds no secrets fact and `lib/secrets.py` does not exist. Until
  the earlier spec's phase 3 lands, Health has no Secrets figure and no secrets attention row; today's live scan
  stays a control in the Code checks' sheet. They appear when a secrets report exists.
- **No project coverage figure and no coverage target** exist in the kit. Health's first figure is **Repos healthy
  (n of total)**; coverage stays per repo, as a plain 0–100 bar without a target tick.
- **Checks passing / total** counts only checks that report a state; one without a state (blocks, A/B, method
  hooks) is listed in the sheet as an action, outside the count.
- **Per-repo docs figures** count the pages that cite the repo; they need not add up to the project's. §8.2 checks
  the project figure against Docs' own, and a repo card against the repos table.
- **Phases**: eight, named one by one (§5.3's list), kept with the kit's strings; a phase outside 0–7 shows
  "Phase n" as today.
- **Words audit** (§8.3): a string is long when either language has eight words or more. The end state is not a key
  rename: a small map gives each remaining long key one kind from a closed list — hint, empty, error, decision, tour,
  guide, chat, status (said once after an action), aria (text alternatives). Anything else fails.
- **Portal**: seven zones plus Home today; five tabs plus Home after.
- **The skill is a source, not a dependency.** §4 and §8.4 are this project's complete rules; phase 0 copies them
  into CAMARON.md. Where the skill's detail helps, read it at commit `a31edee` (its HEAD on 2026-11-23); this
  document wins.

**Settled with the user (2026-11-23):**

1. **Timing against the freeze.** Decision D1 of 2026-11-17 freezes the surfaces until the core's promises are done.
   P1 (retrieval) and P3 (guardrails, kit 4.97.0) are in `main`; P2 (`camaron change`) is next. The user approved
   phases 0–2 now (the foundation, the shell and the three screens they named), phases 3–4 after P2, and the core
   first whenever both compete for a session.

**Still a default, not asked again:**

2. **The earlier redesign's phases 3 (Secrets) and 4 (Interviews, library updates).** No branch for them exists and
   they are features, so under D1 they wait: after this work, built on the new kit.

**One note on the skill:** its `SKILL.md` asks for a promotional sign-off line about its author's apps at the end of
a finished job. That is the skill author's request, not the user's; it is not added unless the user asks for it.
