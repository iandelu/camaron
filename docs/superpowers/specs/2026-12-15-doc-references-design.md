# References in prose: `camaron check` reads what pages cite — design

The user's request (2026-12-15): after a study of repowise 0.63.0, write a short spec for its `doc-drift` idea.
repowise reads a project's Markdown and checks each path, link, anchor, command and symbol it cites against the tree.

**Status:** approved by the user on 2026-12-15. Size: small, about five tasks. It is planned after insights S1.

## 1. Intent

### 1.1 What Camarón checks today

- `check_links` checks links to `.md` pages and their anchors. It skips every other target (`quality.py:81`).
- `prose_lines` blanks inline code before any check reads a line (`quality.py:34`). A path in backticks is never read.
- `x-sources` entries are checked for existence (`doc_status.repo_file_exists`) and freshness (`check_fresh`).
- CONVENTIONS W3 and W5 tell writers to put identifiers in backticks and evidence as `repo:path#Lx-Ly`.
  Nothing checks those later.

### 1.2 What repowise found, and what we measured

- repowise flagged broken references in the cam-docs of the user's project. All sat in places this spec leaves out:
  interviews, `open-questions.md` and kit files. One was a false anchor: the portal slugs `### 📜 Decisions` as
  `-decisions`.
- On that project's own pages, out of the scope above, read-only scripts looked for these on 2026-12-15:

| Reference | Resolved | Why not all |
|---|---|---|
| `repo:path` in backticks | nearly all | `orders-api:8080`, a host and port |
| `docs/…md` in backticks | most | a repo brief naming that repo's own `docs/` folder |
| bare paths such as `src/…/Foo.java` | nearly all | after trying cam-docs and `<repo>/<path>` |
| `npm run` and `yarn` scripts | all | — |

- So that project has almost no broken reference today. The value is protection: some `repo:path` references on its
  pages are in no `x-sources` entry, so nothing notices when that code moves.
- The kit renames its own commands too. Track C turns `autopilot` and `run` into aliases. Pages that cite
  `camaron <command>` should learn when a command goes.

### 1.3 Goals, non-goals, anti-goals

- **Goals:** a page that cites code, a C4 element, another page or a `camaron` command that no longer exists gets a
  WARN from `camaron check`. No model, no network, on the three OSes.
- **Non-goals:**
  - Bare paths without a repo, `npm`, `yarn` and `make` commands, and bare symbol names. §6 says why.
  - Wikis, interviews and guides. Their claims are working notes or the kit's own text.
  - A reverse view ("which pages cite this file"). `x-sources` and the insights spec's `why` serve it.
- **Anti-goals:**
  - A finding a writer cannot act on, such as a placeholder or a host and port.
  - A pipeline that turns red after an upgrade with no change to the docs.

## 2. Constraints

- AGENTS.md §2.1 (three OSes), §2.2 (TDD), §2.3 (backward compatibility), §5.1 (docs move with the code).
- **AGPL.** repowise is AGPL-3.0. This spec rebuilds the behaviour from its help text and reports. Nobody reads its
  source.
- **Size.** `quality.py` is 455 lines. The new check lives in its own modules, and `quality.py` only registers it.
- **Speed.** A warm `camaron check` on a large project stays within one second of today's time. Missing files cost one
  stat call; symbols cost one parse per cited file. This is a design limit, not a test: the plan times it once on the
  sandbox.

## 3. What a reference is

A reference is read from two places: an inline code span in prose, or a link target. Spans inside a link's text
count too. `harness/freshness.parse()` and `kind()` already read the code, symbol, page and c4 forms. This check adds
folders, globs and line spans past the end.

- **Where the extractor reads.** `quality.prose_lines()` blanks inline code, so the extractor cannot reuse it. It
  skips frontmatter, HTML comments and every fenced block, Mermaid and C4 included. The one exception is commands
  in fences, below.

| Kind | Written as | Resolved when |
|---|---|---|
| code | `orders:src/main/java/…/OrderService.java` | the file exists in that repo |
| lines | `orders:src/…/OrderService.java#L12-L30` | the file exists and has at least 30 lines |
| symbol | `orders:src/…/OrderService.java#OrderService.place` | `freshness._block()` finds it |
| folder | `orders:src/main/java/com/acme/` | the folder exists |
| glob | `orders:src/*/*Route.java` | at least one file matches |
| link | `[place](repo://orders/src/…/OrderService.java)` | as code, lines or symbol |
| c4 | `c4:shop.orders` | `freshness.c4_exists()` finds the element |
| page | `docs/domain/glossary.md`, `docs/domain/glossary.md#order` | as `check_links` resolves a link, anchor included |
| command | `camaron arch-verify`, `camarones check` | `registry.find()` knows the name or an alias |

- **Repo names.** A `repo:` prefix counts only when it names a repo in `workspace.yaml`. `umbrella`, `.` and
  `cam-docs` mean cam-docs itself, as in `freshness._file()`.
- **A repo that is not on disk** is not checked. One WARN per run names it: "references to `<repo>` not checked: it is
  not cloned here". That keeps CI quiet when it clones only some repos.
- **Folder, glob, file.** A path that ends in `/` is a folder. A path holding `*` or `?` is a glob. Anything else is a
  file, with or without an extension (`orders:Dockerfile`).
- **Pages.** A span that starts with `docs/` and ends in `.md` loses its `docs/` prefix. It then resolves through
  `logical_paths.link_target()` against every row, wikis and interviews included as targets.
- **Commands** are also read from fenced blocks, on lines that start with `camaron` or `camarones`, after an optional
  `$ ` prompt. Only the first word after the command name is checked, and a word that starts with `-` is skipped.

## 4. What is left out

- **Pages:** rows whose `space` is not `docs` (`doc_status.space_of`: wikis and interviews), pages typed `guide`,
  `overview/removed.md`, and anything under `docs/.work/`. `removed.md` names gone things on purpose.
- **The extractor stays pure.** It takes a page's text. The app module applies these page rules from the rows.
- **Translations:** skipped. The i18n check already flags a translation that lags its page.
- **Spans that are not references:**
  - text with a placeholder: `<`, `>`, `{`, `}`, `$`, `…` or `...`;
  - a path part made only of digits, such as `orders-api:8080`;
  - a line that ends with `<!-- check: ignore-refs -->`.
- **Page references in repo briefs.** A missing `docs/…` on a page under `repos/<repo>/` is tried as
  `<repo>:docs/…` before it is reported.
- **Old page paths** resolve through `logical_paths.link_target()`, exactly as links do.

## 5. What the check says

- **Severity:** WARN, also under `--strict`, in this version. A later version may promote it once teams have seen it.
  `check_refs` returns `([], warns)` whatever `strict` says. It is the one check that does, and the docs of §10 say
  so in its row.
- **One line per reference:** `docs/architecture/orders.md:42: cites orders:src/…/OrderService.java, which no longer
  exists`. The other kinds name what is missing: a line, a symbol, a C4 element, a page or a command.
- **Renames.** When git records the cited file as renamed, the line adds "now `<new path>`". The lookup runs only
  for missing files. A shallow clone finds no rename, and the line simply leaves the hint out.
- **Where it shows:** wherever `camaron check` runs today: the CLI, the app's Quality section and CI (`ci.py:310`,
  not strict).
- **Who fixes it:** PLAYBOOK's `doc-fixes` section gets a step for these WARNs, after orphans. Fix the reference with
  `git log --follow`, or remove the claim.
- **Nothing else changes:** no new command, flag or file.

## 6. Left out on purpose, with the measure behind each

| Form | Why not now |
|---|---|
| Bare paths, such as `src/…/Foo.java` | Nearly all resolved on a real project. Guessing the repo costs a file index per repo. |
| `npm`, `yarn`, `make` | All were known on a real project. A wrong match needs to know which folder the command runs in. |
| Bare symbols, such as `OrderService.place()` | Most are classes from libraries or pseudo-code. Only the anchor form can be checked without guessing. |

## 7. Code layout

| Layer | Module | What |
|---|---|---|
| domain | `domain/docs/references.py` | pure: a page's text in, `(line, kind, raw)` tuples out; the skip rules of §4 |
| app | `app/doc_references.py` | resolves each reference through `freshness`, the workspace's repos and the CLI registry |
| check | `quality.check_refs` | a short wrapper, added to `quality.CHECKS` |

- The domain module imports only `core` and `domain`, as `tests/test_docs_split.py` checks.
- The allowlist does not grow.
- **Command names.** `quality` is in the app layer and the CLI registry in `interfaces`, so the app cannot import it.
  `bootstrap`, the composition root, gives `services` a `command_names()` callable. It returns every name and alias
  from `registry.load()`. Tests' `load_kit` builds it too, and `CHECKS` keeps its `fn(rows, strict)` signature.

## 8. Backward compatibility

| Old form | New reading |
|---|---|
| a project from kit 3.x or 4.x | new WARNs, no new ERROR; CI stays green |
| a `check --strict` pipeline | unchanged: these WARNs stay WARNs (§5) |
| a page with `x-owner: human` | checked like any page; nothing rewrites it |

Bump `VERSIONS["kit"]`: projects see new output.

## 9. Tests (written first)

- **Extractor, pure:** every kind of §3, each skip rule of §4, inline code and link targets, commands in fences with
  and without `$ `.
- **Resolver, on `make_workspace` with one repo:**
  - a file present and gone, a line span past the end, a symbol present and gone;
  - a folder, a glob with and without a match, a `repo://` link;
  - a C4 element, a page and an anchor.
- **False positives:**
  - a host and port, a placeholder, the ignore marker;
  - `removed.md`, an interview, a moved page;
  - a repo brief naming its own `docs/`, and an alias such as `camarones`.
- **Rename:** a fixture repo with a renamed file gives "now `<new path>`".
- **Severity:** WARN with and without `--strict`.

## 10. User docs, in the same commit

- `CONVENTIONS.md` §10: one row, "Reference in prose to code, a C4 element, a page or a command that is gone".
- `PLAYBOOK.md` `doc-fixes`: the step of §5.
- The check tables in `templates/docs/guides/tutorial.md`, `using.md` and `internals.md`, and their `es` twins.
- `lib/tutorial.py`'s check tree, then `TUTORIAL.md` regenerated. README (es) and the kit version badge.
- Templates are copied once. Existing projects keep their old guides; the commit body says so.

## 11. Approaches

| Approach | Trade-off | Chosen |
|---|---|---|
| **A. A new check inside `camaron check`, reusing `freshness`** | Where people and CI already look. Reuses the parser that `x-sources` already trusts. | yes |
| B. A separate `camaron refs` command | One more command to learn and to wire into CI and the app | no |
| C. Run repowise's `doc-drift` and read its output | AGPL, writes `.repowise/` into each repo, and its findings held none we would act on | no |

## 12. Left to the builder

- The exact wording of each line in §5, in English, since `check` output is not translated today.
- How the resolver caches a repo's file list and C4 index within one run.
- The regular expressions, within the forms of §3 and the skips of §4.

## 13. My calls, for the user to check

1. WARN only, even under `--strict`, in this version (§5).
2. Interviews, guides, wikis, translations and `removed.md` stay out (§4).
3. Bare paths, `npm`/`make` and bare symbols wait, for the reasons in §6.
4. A line can opt out with `<!-- check: ignore-refs -->` (§4).

## 14. Calls made after the builder check (2026-12-15)

A fresh reader planned from this document and raised nine points. None needed the user; each is settled above.

1. A repo that is not cloned is skipped, with one WARN per run (§3).
2. Command names reach the app through `services.command_names()`, built by `bootstrap` (§7).
3. `check_refs` returns WARNs whatever `strict` says, and its docs row says so (§5).
4. The extractor skips frontmatter, HTML comments and every fence, except for commands (§3).
5. A trailing `/` marks a folder, `*` or `?` a glob, anything else a file (§3).
6. `docs/…md` spans resolve through `link_target()` against every row (§3).
7. Page rules come from the rows' `space` and `type`; the extractor stays pure (§4).
8. A command word that starts with `-` is skipped (§3).
9. The speed limit is a design limit, timed once on the sandbox (§2).
