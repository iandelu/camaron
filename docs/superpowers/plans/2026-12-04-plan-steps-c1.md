# The plan as optional steps, C1 (backend) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every unit of the plan reads as a step with one state and one action, modules and single steps can be left
out, and any agent gets a step's prompt, or one loop prompt for everything, from `camaron next`, the app's routes and
the wizard.

**Architecture:** A pure step model in `lib/domain/plan/steps.py` (the readiness rule moves there from `plan.py`).
`plan.py` learns two notes, `MODULE_OFF` and `SKIPPED`, in `sync()`, plus `skip()`, `restore()` and two prompt changes.
A use case, `lib/app/steps.py`, builds the listing and the prompts. The CLI, two HTTP routes and the wizard read it.
Nothing launches an agent here, and nothing is removed: that is C3.

**Tech Stack:** Python 3.11+, pytest (`uv run pytest`), argparse, questionary (wizard), the kit's router.

**Spec:** `docs/superpowers/specs/2026-12-04-plan-as-steps-design.md` (§3, §4, §5, §6.1, §6.2, §6.4, §9, §10). C2,
C3 and the app's screens have their own plans.

All paths below are relative to `.camarones/` unless they start with `docs/`, `tests/` or `README.md`.

## Deviations from the spec (my calls, for review)

- The loop prompt (spec §5.3) adds `--lang <lang>` to `prompt <id>`, so an English team gets English talk lines. It
  also tells the agent to skip the step prompt's last point, which would otherwise stop it after every step.
- The wizard's modules screen sits in the Plan section, not in setup (spec §6.4): the wizard never picks a profile.
- `camaron next` is a `cli` command. The app reads the same data from its own routes (Task 9).

## Global Constraints

- AGENTS.md in full: macOS, Windows and Linux; test first; `encoding="utf-8"` and `newline="\n"` on every write;
  every user string in `es` and `en`; conventional commits; **no AI co-author or "Generated with" line**; stage only
  this work's hunks.
- Layers (`tests/test_architecture.py`): `lib/domain/plan/` imports only `core` and `domain`. New code in `app/` and
  `interfaces/` never imports `lib.machine` or another adapter directly: it goes through `services`. The allowlist
  (`tests/architecture/allowlist.yaml`) must not grow.
- Backward compatibility (spec §9): a `workspace.yaml` with no `project.modules` means every module on; a unit
  `dropped` with no `SKIPPED` note keeps today's rules; `plan drop`, `plan next` and `prompt` behave as before.
- Exact constants (Task 1): `SKIPPED = "Skipped by a person"`, `MODULE_OFF = "Module turned off (plan modules)"`.
- The two locked modules are `discover` and `upkeep`. A `false` for them is ignored everywhere.
- `VERSIONS["kit"]` becomes `4.99.0` once, in the last task.
- Tests run with `uv run pytest <file> -q` for one file and `uv run pytest -n auto -q` for the suite.
- Pushing, opening a PR or merging needs the user's go-ahead.

## Review Focus

1. **A project made by kit 4.96**, with a unit in progress, a redone unit, a plugin's unit type and no
   `modules` key: it must list its steps with no error. Pinned in Task 6 (`test_a_project_from_kit_4_96_lists_its_steps`).
2. **Running `sync()` twice** with modules off: the second run must change nothing. Pinned in Task 3
   (`test_sync_twice_changes_nothing`).
3. **A unit id with a colon** (`discovery:api`) in a URL: the app must reach its prompt. Pinned in Task 9
   (`test_a_unit_id_with_a_colon_reaches_its_prompt`).
4. **A terminal with no clipboard tool**, or output piped to a file: `next --prompt` prints the prompt and exits 0.
   Pinned in Task 7 (`test_with_no_clipboard_tool_copy_says_no`) and Task 8
   (`test_next_prompt_prints_without_a_clipboard_tool`).
5. **Non-ASCII text on Windows' clipboard** (`clip` reads UTF-16LE). Pinned in Task 7
   (`test_copy_sends_the_text_to_the_tool`).

---

### Task 1: The readiness rule moves to the domain

**Files:**
- Create: `lib/domain/plan/__init__.py`, `lib/domain/plan/steps.py`
- Modify: `lib/plan.py:43` (`DONE`), `lib/plan.py:305-335` (`available`, `AWAITING`, `awaiting`)
- Test: `tests/test_plan_steps_domain.py`

**Interfaces:**
- Produces, in `lib/domain/plan/steps.py`:
  - `DONE = ("done", "dropped")`, `AWAITING = "awaiting approval"`, `SKIPPED`, `MODULE_OFF` (values in Global
    Constraints).
  - `awaiting(u: dict) -> bool`
  - `available(units: list[dict]) -> list[dict]`: today's `plan.available()` body, moved verbatim, reading `units`.
  - `unmet(u: dict, units: list[dict]) -> list[str]`: the ids from the same waits-on rule whose status is not in
    `DONE`, sorted.
- `plan.DONE`, `plan.AWAITING`, `plan.awaiting` and `plan.available(data=None)` stay, as thin delegates. `plan.py`
  imports the module as `from .domain.plan import steps as step_rules`.

- [ ] **Step 1: Write the failing tests**

```python
"""The plan's pure rules (spec 2026-12-04-plan-as-steps §4): which units are ready, and why the others wait."""
from __future__ import annotations

from lib.domain.plan import steps as rules


def u(id_, status="todo", deps=(), soft=(), phase=1, type_="discovery", runner="agent", notes="", **kw):
    return {"id": id_, "type": type_, "phase": phase, "runner": runner, "title": id_, "status": status,
            "deps": list(deps), **({"soft": list(soft)} if soft else {}), "repo": None, "notes": notes,
            "updated": None, **kw}


def test_a_unit_is_ready_when_its_deps_are_done_or_dropped():
    units = [u("a", "done"), u("b", "dropped"), u("c", deps=["a", "b"]), u("d", deps=["c"])]
    assert [x["id"] for x in rules.available(units)] == ["c"]


def test_doing_comes_first_then_todo_then_blocked():
    units = [u("t", phase=2), u("b", "blocked", phase=1), u("d", "doing", phase=3)]
    assert [x["id"] for x in rules.available(units)] == ["d", "t", "b"]


def test_a_unit_awaiting_approval_is_not_ready():
    units = [u("a", "blocked", notes="awaiting approval: review its pages")]
    assert rules.awaiting(units[0]) and rules.available(units) == []


def test_a_redone_unit_waits_for_a_redo_up_its_chain():
    units = [u("a", redo="2026-11-01"), u("b", "done", deps=["a"]), u("c", deps=["b"], redo="2026-11-02")]
    assert [x["id"] for x in rules.available(units)] == ["a"]
    assert rules.unmet(units[2], units) == ["a"]


def test_plan_available_is_the_domain_rule(wired):
    data = wired.plan.sync()
    assert wired.plan.available(data) == rules.available(data["units"])
    assert wired.plan.DONE == rules.DONE and wired.plan.AWAITING == rules.AWAITING
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_plan_steps_domain.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'lib.domain.plan'`.

- [ ] **Step 3: Create the package and move the rule**

`lib/domain/plan/__init__.py` holds one docstring line: `"""The plan's pure rules: ready units, steps, modules."""`.
`steps.py` starts with a docstring naming spec 2026-12-04-plan-as-steps, then the constants and the three functions
above. `available` keeps its inner `waits_on` closure; `unmet` reuses it (lift it to a private `_waits_on(u, units)`).
In `plan.py`, replace the bodies; keep `AWAITING` and `DONE` as names bound to `step_rules`'s.

- [ ] **Step 4: Run the new tests and the plan's neighbours**

Run: `uv run pytest tests/test_plan_steps_domain.py tests/test_app_summary.py tests/test_approval.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/domain/plan .camarones/lib/plan.py tests/test_plan_steps_domain.py
git commit -m "refactor(plan): the readiness rule lives in the domain, as the steps will need it"
```

### Task 2: The step model and the modules of the unit types

**Files:**
- Modify: `lib/domain/plan/steps.py`, `lib/pipelines/units.yaml` (a `module:` on every type)
- Test: `tests/test_plan_steps_domain.py`

**Interfaces:**
- Consumes: Task 1's `available`, `unmet`, `awaiting`, constants.
- Produces, in `lib/domain/plan/steps.py`:
  - `MODULES: tuple[str, ...] = ("discover", "interviews", "repos", "wikis", "architecture", "domain", "decisions",
    "flows", "translation", "deliver", "upkeep", "extras")`
  - `LOCKED = ("discover", "upkeep")`
  - `MODULE_NAMES: dict[str, dict[str, str]]`, keyed by module then `"en"`/`"es"`: Discover/Descubrir,
    Interviews/Entrevistas, Repos/Repos, Wikis/Wikis, Architecture/Arquitectura, Domain and data/Dominio y datos,
    Decisions and quality/Decisiones y calidad, Flows/Flujos, Translation/Traducción, Delivery/Entrega,
    Upkeep/Mantenimiento, Extras/Extras.
  - `module_of(type_: str, types: Mapping[str, dict]) -> str`: the type's `module` when it is in `MODULES`, else
    `"extras"`.
  - `module_on(module: str, chosen: Mapping[str, bool]) -> bool`: `True` for `LOCKED`; else
    `chosen.get(module) is not False`.
  - `is_step(u: dict) -> bool`: `u["status"] != "dropped" or u.get("notes") == SKIPPED`.
  - `build(units, types, *, title: Callable[[dict], str], how: Callable[[dict], str],
    last_note: Callable[[str], str]) -> list[dict]`. Each step is
    `{"id", "title", "phase", "module", "kind", "state", "waits_on", "how", "last_note"}`.
  - `progress(steps: list[dict]) -> dict`: `{"done": int, "total": int, "skipped": int}`; `total` leaves skipped
    steps out.
  - `modules(units, types, chosen: Mapping[str, bool], lang: str) -> list[dict]`: one
    `{"id", "name", "on", "locked", "steps", "done"}` per module, in `MODULES` order; `extras` only when it has units.
    A module's `steps` counts its steps plus its `MODULE_OFF` units; `done` counts those that are done.

`state` rules, in this order: `done` → `done`; `dropped` → `skipped`; `doing` → `doing`; awaiting → `approval`;
`blocked` → `blocked`; `todo` in `available` → `ready`; else `waiting`. `kind` is `"kit"` when `runner == "wizard"`,
else `"agent"`. `waits_on` is `unmet(...)` for `waiting`, else `[]`. Order: the units `available()` returns, then the
other steps sorted by `phase` (a stable sort keeps the plan's order inside a phase).

- [ ] **Step 1: Add the failing tests to `tests/test_plan_steps_domain.py`**

```python
from lib.harness import pipeline

TYPES = {"discovery": {"module": "discover"}, "setup": {"module": "discover"}, "repo-wiki": {"module": "wikis"},
         "domain": {"module": "domain"}}
SPEC_MODULES = {
    "discover": {"setup", "discovery", "discovery-cross", "quick-overview"},
    "interviews": {"questionnaire", "answers", "interview-context", "interview-language", "interview-history"},
    "repos": {"repo-brief"}, "wikis": {"repo-wiki"}, "architecture": {"arch-system", "deployment"},
    "domain": {"domain", "data"}, "decisions": {"decisions-quality", "security-review", "architecture-review"},
    "flows": {"flows-catalog", "flow", "diagrams"}, "translation": {"i18n"},
    "deliver": {"portal", "ci", "confirm", "handover", "eval-questions"},
    "upkeep": {"review-fixes", "doc-fixes", "refresh-docs", "integrate"},
}


def build(units):
    return rules.build(units, TYPES, title=lambda x: x["id"].upper(), how=lambda x: f"how {x['id']}",
                       last_note=lambda i: "")


def test_every_state():
    units = [u("s", "done", type_="setup", runner="wizard"), u("a", "doing"), u("b"), u("c", deps=["b"]),
             u("p", "blocked", notes="awaiting approval: x"), u("k", "blocked"),
             u("x", "dropped", notes=rules.SKIPPED), u("y", "dropped", notes="Not part of the selected profile")]
    assert {s["id"]: s["state"] for s in build(units)} == {
        "s": "done", "a": "doing", "b": "ready", "c": "waiting", "p": "approval", "k": "blocked", "x": "skipped"}


def test_ready_steps_come_first_then_the_plan_order():
    units = [u("s", "done", phase=0), u("c", deps=["b"], phase=1), u("b", phase=2), u("a", "doing", phase=3)]
    assert [s["id"] for s in build(units)] == ["a", "b", "s", "c"]


def test_a_step_carries_what_the_person_needs():
    units = [u("setup", "done", type_="setup", runner="wizard", phase=0), u("w", deps=["setup", "z"], type_="repo-wiki"),
             u("z")]
    by = {s["id"]: s for s in build(units)}
    assert by["w"] == {"id": "w", "title": "W", "phase": 1, "module": "wikis", "kind": "agent", "state": "waiting",
                       "waits_on": ["z"], "how": "how w", "last_note": ""}
    assert by["setup"]["kind"] == "kit"


def test_a_type_with_no_module_goes_to_extras():
    assert rules.module_of("acme-scan", TYPES) == "extras"
    assert rules.module_of("domain", {"domain": {"module": "nonsense"}}) == "extras"


def test_modules_are_on_unless_turned_off_and_two_never_turn_off():
    assert rules.module_on("wikis", {}) and not rules.module_on("wikis", {"wikis": False})
    assert rules.module_on("discover", {"discover": False}) and rules.module_on("upkeep", {"upkeep": False})


def test_progress_counts_done_over_steps_not_skipped():
    units = [u("a", "done"), u("b"), u("x", "dropped", notes=rules.SKIPPED), u("y", "dropped")]
    assert rules.progress(build(units)) == {"done": 1, "total": 2, "skipped": 1}


def test_modules_list_their_steps_in_order():
    units = [u("s", "done", type_="setup"), u("w", "dropped", type_="repo-wiki", notes=rules.MODULE_OFF)]
    got = rules.modules(units, TYPES, {"wikis": False}, "es")
    assert [m["id"] for m in got] == [m for m in rules.MODULES if m != "extras"]
    assert got[0] == {"id": "discover", "name": "Descubrir", "on": True, "locked": True, "steps": 1, "done": 1}
    assert next(m for m in got if m["id"] == "wikis") == {
        "id": "wikis", "name": "Wikis", "on": False, "locked": False, "steps": 1, "done": 0}


def test_every_kit_unit_type_has_the_module_of_the_spec():
    got: dict = {}
    for name, t in pipeline.types().items():
        got.setdefault(t.get("module"), set()).add(name)
    assert got == SPEC_MODULES
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_plan_steps_domain.py -q`
Expected: FAIL, `AttributeError: module 'lib.domain.plan.steps' has no attribute 'build'` (and the units.yaml test
fails on `None`).

- [ ] **Step 3: Implement the model, and add `module:` to each type in `units.yaml`**

Give every type the module of `SPEC_MODULES`. Write `module` right after `phase` in each flow mapping, and add one
line to the file's header comment: "module groups the types into the parts a team can turn off (plan modules)."

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/test_plan_steps_domain.py tests/test_unit_titles.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/domain/plan/steps.py .camarones/lib/pipelines/units.yaml tests/test_plan_steps_domain.py
git commit -m "feat(plan): a step model over the units, and the module of every unit type"
```

### Task 3: Modules in the workspace and in `sync()`

**Files:**
- Modify: `lib/adapters/stores/workspace.py` (after `set_wiki_repos`), `lib/ports/workspace_store.py`, `lib/plan.py`
  (`sync`, lines 209-282)
- Test: `tests/test_plan_steps.py`

**Interfaces:**
- Consumes: Task 2's `module_of`, `module_on`; Task 1's `MODULE_OFF`.
- Produces:
  - `workspace.modules() -> dict[str, bool]`: `project.modules` as `{id: value is not False}`; `{}` when the map is
    missing or not a mapping.
  - `workspace.set_modules(changes: dict[str, bool]) -> None`: merges `changes` into `project.modules` and saves.
  - Both declared on the `WorkspaceStore` port, with the same signatures.
  - `plan.MODULE_OFF` (bound to `step_rules.MODULE_OFF`).

`sync()` changes, nothing else:
1. Read `chosen = services.current().workspace.modules()` once.
2. In the blueprint loop, `MODULE_OFF` joins `OFF_PROFILE` and `DISABLED` in the notes that return a unit to `todo`.
3. In the leftover loop, first: a leftover whose notes are `MODULE_OFF` returns to `todo` with empty notes.
4. Last, before `data["units"] = merged`: every unit in `todo` or `blocked` whose module is off becomes `dropped`
   with notes `MODULE_OFF`. Use `pipeline.types()` for the types.

- [ ] **Step 1: Write the failing tests**

```python
"""Modules and skipped steps in the stored plan (spec 2026-12-04-plan-as-steps §3, §4.2)."""
from __future__ import annotations


def test_the_store_reads_a_missing_map_as_all_on(wired):
    assert wired.services.workspace.modules() == {}
    wired.services.workspace.set_modules({"wikis": False})
    wired.services.workspace.set_modules({"flows": False})
    assert wired.services.workspace.modules() == {"wikis": False, "flows": False}


def test_a_module_turned_off_drops_its_open_units_and_on_brings_them_back(wired):
    wired.plan.sync()
    wired.services.workspace.set_modules({"flows": False})
    cat = wired.plan.get(wired.plan.sync(), "flows-catalog")
    assert (cat["status"], cat["notes"]) == ("dropped", wired.plan.MODULE_OFF)
    wired.services.workspace.set_modules({"flows": True})
    cat = wired.plan.get(wired.plan.sync(), "flows-catalog")
    assert (cat["status"], cat["notes"]) == ("todo", "")


def test_a_done_unit_stays_done_when_its_module_turns_off(wired):
    wired.plan.sync()
    wired.plan.set_status("domain", "done")
    wired.services.workspace.set_modules({"domain": False})
    data = wired.plan.sync()
    assert wired.plan.get(data, "domain")["status"] == "done"
    assert wired.plan.get(data, "data")["notes"] == wired.plan.MODULE_OFF


def test_the_locked_modules_never_turn_off(wired):
    wired.services.workspace.set_modules({"discover": False})
    assert wired.plan.get(wired.plan.sync(), "setup")["status"] == "todo"


def test_sync_twice_changes_nothing(wired):
    wired.services.workspace.set_modules({"interviews": False, "wikis": False})
    first = wired.plan.sync()
    assert wired.plan.sync()["units"] == first["units"]


def test_a_dynamic_unit_follows_its_module(wired):
    wired.plan.sync()
    wired.plan.add("flow:checkout", "Flow: checkout")
    wired.services.workspace.set_modules({"flows": False})
    assert wired.plan.get(wired.plan.sync(), "flow:checkout")["notes"] == wired.plan.MODULE_OFF
    wired.services.workspace.set_modules({"flows": True})
    assert wired.plan.get(wired.plan.sync(), "flow:checkout")["status"] == "todo"
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_plan_steps.py -q`
Expected: FAIL, `AttributeError` on `modules` / `MODULE_OFF`.

- [ ] **Step 3: Implement the store functions, the port lines and the four `sync()` changes**

- [ ] **Step 4: Run the tests and the services check**

Run: `uv run pytest tests/test_plan_steps.py tests/test_services.py tests/test_plan_wiki.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/adapters/stores/workspace.py .camarones/lib/ports/workspace_store.py .camarones/lib/plan.py tests/test_plan_steps.py
git commit -m "feat(plan): modules a team turns off leave the plan, and come back when turned on"
```

### Task 4: Skip and restore

**Files:**
- Modify: `lib/plan.py` (after `redo`, around line 480; and the per-repo revival in `sync`, line 228)
- Test: `tests/test_plan_steps.py`

**Interfaces:**
- Consumes: Task 1's `SKIPPED`, `DONE`.
- Produces:
  - `plan.SKIPPED`.
  - `plan.skip(uid: str) -> dict`, `@locked`: returns `{"unit": <the unit>, "dependents": [ids]}`. `dependents` are
    the units with `uid` in their `deps` or `soft` whose status is `todo`, `doing` or `blocked`, in plan order.
    - A `done` unit raises `ValueError(f"{uid} is done — use `{cli_cmd()} plan redo {uid}` to go over it again")`.
    - Any other `dropped` unit raises `ValueError(f"{uid} is not in the plan ({notes})")`; one already skipped
      returns as it is.
    - Sets `status` `dropped`, `notes` `SKIPPED`, `updated` `now()`; appends `- <updated> **<uid>** → skipped` to
      `LOG`.
  - `plan.restore(uid: str) -> dict`, `@locked`: a unit not `dropped` with `SKIPPED` raises
    `ValueError(f"{uid} is not skipped")`. Sets `todo`, empty notes, `updated`; logs `→ restored`. Returns the unit.
- `sync()`'s per-repo revival (`cur.get("status") == "dropped" and bu.get("repo") in repos`) also requires
  `cur.get("notes") != SKIPPED`.

- [ ] **Step 1: Add the failing tests to `tests/test_plan_steps.py`**

```python
import pytest

DISCOVERY = ("setup", "discovery:api", "discovery:web", "discovery:worker")


def test_skip_drops_with_its_note_and_lists_live_dependents(wired):
    wired.plan.sync()
    r = wired.plan.skip("discovery-cross")
    assert (r["unit"]["status"], r["unit"]["notes"]) == ("dropped", wired.plan.SKIPPED)
    assert "domain" in r["dependents"] and "setup" not in r["dependents"]
    assert "**discovery-cross** → skipped" in wired.plan.LOG.read_text(encoding="utf-8")


def test_a_skipped_step_counts_as_done_for_the_steps_after_it(wired):
    wired.plan.sync()
    for x in DISCOVERY:
        wired.plan.set_status(x, "done")
    wired.plan.skip("discovery-cross")
    assert "interview-context" in {u["id"] for u in wired.plan.available()}


def test_skip_refuses_a_done_unit_and_points_to_redo(wired):
    wired.plan.sync()
    wired.plan.set_status("setup", "done")
    with pytest.raises(ValueError, match="plan redo setup"):
        wired.plan.skip("setup")


def test_sync_never_revives_a_skipped_per_repo_unit(wired):
    wired.plan.sync()
    wired.plan.skip("repo-brief:api")
    assert wired.plan.get(wired.plan.sync(), "repo-brief:api")["notes"] == wired.plan.SKIPPED


def test_a_dropped_unit_without_the_note_keeps_todays_rule(wired):
    wired.plan.sync()
    wired.plan.set_status("repo-brief:api", "dropped")
    assert wired.plan.get(wired.plan.sync(), "repo-brief:api")["status"] == "todo"


def test_modules_leave_a_skipped_unit_alone(wired):
    wired.plan.sync()
    wired.plan.skip("flows-catalog")
    wired.services.workspace.set_modules({"flows": False})
    wired.plan.sync()
    wired.services.workspace.set_modules({"flows": True})
    assert wired.plan.get(wired.plan.sync(), "flows-catalog")["notes"] == wired.plan.SKIPPED


def test_restore_brings_a_skipped_unit_back(wired):
    wired.plan.sync()
    wired.plan.skip("domain")
    u = wired.plan.restore("domain")
    assert (u["status"], u["notes"]) == ("todo", "")
    assert "**domain** → restored" in wired.plan.LOG.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="not skipped"):
        wired.plan.restore("domain")


def test_skip_works_on_a_dynamic_unit(wired):
    wired.plan.sync()
    wired.plan.add("flow:checkout", "Flow: checkout")
    assert wired.plan.skip("flow:checkout")["unit"]["notes"] == wired.plan.SKIPPED
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_plan_steps.py -q`
Expected: FAIL, `AttributeError: module 'lib.plan' has no attribute 'skip'`.

- [ ] **Step 3: Implement `skip`, `restore` and the revival guard**

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/test_plan_steps.py tests/test_plan_wiki.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/plan.py tests/test_plan_steps.py
git commit -m "feat(plan): skip a step and restore it; sync never brings a skipped one back"
```

### Task 5: The unit prompt: inputs that will not happen, and the new ending

**Files:**
- Modify: `lib/plan.py` (`prompt`, lines 571-691)
- Test: `tests/test_plan_steps.py`

**Interfaces:**
- Consumes: `SKIPPED`, `MODULE_OFF`.
- Produces: `plan.prompt()` with the same signature. Two changes:
  1. A `WITHOUT` block, placed right after the `PROVISIONAL` block in the returned text. It lists the unit's `deps`
     then `soft` ids, in that order and without repeats, whose unit is `dropped` with notes `SKIPPED` or `MODULE_OFF`.
     Its text, with `<ids>` as backticked ids joined by ", ":
     `"\nWITHOUT — <ids> will not happen in this project. Work from the code and the discovery notes; mark what you infer `TODO(question)`.\n"`
  2. The interactive `ask` text becomes:
     ``f"When the unit is done, run `{cli} next` and show the person the ready steps. Go on in this session only if your context is still light. Otherwise, tell them to copy the next step's prompt into a new session: `{cli} next --prompt <id>`."``
     The unattended text stays as it is.

- [ ] **Step 1: Add the failing tests**

```python
def test_the_prompt_says_which_inputs_will_not_happen(wired):
    wired.plan.sync()
    wired.plan.skip("interview-language")
    assert ("WITHOUT — `interview-language` will not happen in this project. Work from the code and the discovery "
            "notes; mark what you infer `TODO(question)`.") in wired.plan.prompt("domain", lang="en")


def test_an_input_whose_module_is_off_counts_too(wired):
    wired.services.workspace.set_modules({"interviews": False})
    wired.plan.sync()
    assert "WITHOUT — `interview-history` will not happen" in wired.plan.prompt("data", lang="en")


def test_with_every_input_on_there_is_no_without_block(wired):
    wired.plan.sync()
    assert "WITHOUT —" not in wired.plan.prompt("domain", lang="en")


def test_the_interactive_ending_hands_over_the_next_prompt(wired):
    wired.plan.sync()
    cli = wired.common.cli_cmd()
    text = wired.plan.prompt("domain", lang="en")
    assert (f"6. When the unit is done, run `{cli} next` and show the person the ready steps. Go on in this session "
            "only if your context is still light. Otherwise, tell them to copy the next step's prompt into a new "
            f"session: `{cli} next --prompt <id>`.") in text
    assert "Camarón wizard" not in text
    assert "This is an unattended run" in wired.plan.prompt("domain", lang="en", unattended=True)
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_plan_steps.py -q -k "prompt or without or ending"`
Expected: FAIL on the `WITHOUT` and ending assertions.

- [ ] **Step 3: Implement both changes in `prompt()`**

- [ ] **Step 4: Run the prompt-related suites**

Run: `uv run pytest tests/test_plan_steps.py tests/test_plugin_prompts.py tests/test_agent_guidance.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/plan.py tests/test_plan_steps.py
git commit -m "feat(plan): a unit's prompt names the inputs that will not happen, and hands over the next prompt"
```

### Task 6: The steps use case: listing, step prompt, loop prompt

**Files:**
- Create: `lib/app/steps.py`
- Test: `tests/test_steps_app.py`

**Interfaces:**
- Consumes: `plan.load`, `plan.title`, `plan.last_note`, `plan.prompt`; `step_rules.build`, `progress`, `modules`;
  `services.current().workspace.modules()`; `lib.harness.pipeline.types`; `lib.common.cli_cmd`, `ws_rel`, `PREFS`,
  `load_json`.
- Produces, in `lib/app/steps.py`:
  - `KIT_HOW = {"setup": "setup", "answers": "interview status", "portal": "portal", "ci": "ci", "confirm": "confirm"}`
  - `how(u: dict) -> str`: a kit unit (`runner == "wizard"`) gives `f"{cli} {KIT_HOW.get(type, 'wizard')}"`; any
    other gives `f"{cli} next --prompt {id}"`.
  - `lang_of(lang: str | None) -> str`: `lang` when it is `es` or `en`; else the `lang` in `PREFS` when it is one
    of them; else `"es"`.
  - `listing(lang: str) -> dict`: `{"progress", "modules", "next", "steps"}`. It reads `plan.load()` and never writes.
    `next` is the first `doing` step of kind `agent`, else the first `ready` step, else `None`.
  - `modules(lang: str) -> list[dict]`: `step_rules.modules(...)` over the stored plan.
  - `loop_prompt(lang: str) -> str`: the fixed text of the test below.
  - `step_prompt(uid: str, lang: str) -> str`: `"all"` gives `loop_prompt(lang)`; any other id gives
    `plan.prompt(uid, lang=lang)`, which raises `KeyError` for an unknown id.

- [ ] **Step 1: Write the failing tests**

```python
"""The plan's steps as the CLI, the app and the wizard read them (spec 2026-12-04-plan-as-steps §4, §5)."""
from __future__ import annotations

import importlib

import pytest

LOOP = ("You are documenting this project with Camarón. From the workspace root, run `{cli} next --json`. Take the "
        "first step whose `kind` is `agent` and whose `state` is `ready`. Run `{cli} prompt <id> --lang {lang}` and do "
        "what it says, following `{playbook}`, except its last point: do not ask me what comes next. Claim the step "
        "with `{cli} plan start <id>`, and close it with `{cli} plan done <id>` or `{cli} plan block <id>`. Then run "
        "`{cli} next --json` again and continue. Stop when no such step is left, or when your context is getting "
        "heavy. Never run a `kit` step, and never take a step another session is `doing`.\n"
        "When you stop, say in at most six lines what you finished, which `kit` steps wait for me, and whether to "
        "paste this prompt again in a new session. Do not spend money, and do not turn on anything that sends code "
        "to a hosted model, without asking me once. Talk to me in {talk}.\n")


def steps():
    return importlib.import_module("lib.app.steps")


def test_listing_holds_progress_modules_next_and_steps(wired):
    wired.plan.sync()
    cli = wired.common.cli_cmd()
    got = steps().listing("en")
    assert set(got) == {"progress", "modules", "next", "steps"}
    assert got["next"] == "setup"
    setup = got["steps"][0]
    assert (setup["id"], setup["kind"], setup["how"]) == ("setup", "kit", f"{cli} setup")
    d = next(s for s in got["steps"] if s["id"] == "discovery:api")
    assert (d["state"], d["waits_on"], d["how"]) == ("waiting", ["setup"], f"{cli} next --prompt discovery:api")


def test_titles_follow_the_language(wired):
    wired.plan.sync()
    assert steps().listing("es")["steps"][0]["title"] == "Entorno listo (herramientas, repos y agentes conectados)"


def test_next_prefers_an_agent_step_in_progress(wired):
    wired.plan.sync()
    wired.plan.set_status("setup", "done")
    wired.plan.set_status("discovery:web", "doing")
    assert steps().listing("en")["next"] == "discovery:web"


def test_listing_never_writes(wired):
    wired.plan.sync()
    before = wired.plan.PLAN.read_bytes()
    steps().listing("en")
    assert wired.plan.PLAN.read_bytes() == before


def test_the_loop_prompt_is_fixed_text(wired):
    fill = {"cli": wired.common.cli_cmd(), "playbook": wired.common.ws_rel(".camarones/PLAYBOOK.md")}
    assert steps().loop_prompt("en") == LOOP.format(**fill, lang="en", talk="English")
    assert steps().loop_prompt("es") == LOOP.format(**fill, lang="es", talk="Spanish")


def test_a_step_prompt_is_the_units_prompt_and_all_is_the_loop(wired):
    wired.plan.sync()
    assert steps().step_prompt("domain", "en") == wired.plan.prompt("domain", lang="en")
    assert steps().step_prompt("all", "es") == steps().loop_prompt("es")
    with pytest.raises(KeyError):
        steps().step_prompt("nope", "en")


def test_lang_falls_back_to_the_machine_then_spanish(wired):
    assert steps().lang_of("en") == "en" and steps().lang_of(None) == "es"
    wired.common.save_json(wired.common.PREFS, {"lang": "en"})
    assert steps().lang_of("") == "en"


def test_a_project_from_kit_4_96_lists_its_steps(wired):
    wired.plan.sync()
    data = wired.plan.load()
    wired.plan.get(data, "setup")["status"] = "done"
    wired.plan.get(data, "discovery:api")["status"] = "doing"
    wired.plan.get(data, "discovery:web").update(status="todo", redo="2026-11-01T10:00:00")
    data["units"].append({"id": "acme-scan", "type": "acme-scan", "phase": 3, "runner": "agent", "title": "Acme scan",
                          "status": "todo", "deps": [], "repo": None, "notes": "", "updated": None})
    wired.plan.save(data)
    ws = wired.services.workspace.workspace()
    ws["project"].pop("modules", None)
    wired.services.workspace.save_workspace(ws)
    by = {s["id"]: s for s in steps().listing("en")["steps"]}
    assert by["discovery:api"]["state"] == "doing" and by["discovery:web"]["state"] == "ready"
    assert (by["acme-scan"]["module"], by["acme-scan"]["state"]) == ("extras", "ready")
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_steps_app.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'lib.app.steps'`.

- [ ] **Step 3: Implement `lib/app/steps.py`**

A module docstring naming the spec. `loop_prompt` builds the `LOOP` text with `cli_cmd()`,
`ws_rel(".camarones/PLAYBOOK.md")`, `lang` and `"Spanish"`/`"English"`.

- [ ] **Step 4: Run the tests and the architecture check**

Run: `uv run pytest tests/test_steps_app.py tests/test_architecture.py tests/test_docs_split.py tests/test_env_split.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/app/steps.py tests/test_steps_app.py
git commit -m "feat(plan): the steps as one listing, a step's prompt, and one loop prompt for any agent"
```

### Task 7: The clipboard becomes a port and an adapter

**Files:**
- Create: `lib/ports/clipboard.py`, `lib/adapters/system/clipboard.py`
- Modify: `lib/app/services.py` (import and field), `lib/bootstrap.py` (provider), `lib/wizard.py:2655-2663`
- Test: `tests/test_clipboard.py`

**Interfaces:**
- Produces:
  - Port `Clipboard(Protocol)` with `def copy(self, text: str) -> bool: ...`, docstring "What the app asks of the
    desktop's clipboard."
  - `lib/adapters/system/clipboard.py`: `_command() -> list[str] | None` returns the resolved argv of `clip` on
    Windows, `pbcopy` on macOS, else `wl-copy` when found, else `xclip -selection clipboard`; `None` when the tool is
    not on PATH. `copy(text: str) -> bool` runs it with the text on stdin (UTF-16LE on Windows, UTF-8 elsewhere),
    `check=True`, `timeout=5`; any exception returns `False`. It uses `IS_WIN`, `IS_MAC` from `lib.core.platform` and
    `which` from `lib.core.process`.
  - `Services.clipboard: Clipboard`; provider `_clipboard` in `bootstrap.py`, like `_launcher`.
  - `wizard.copy_clipboard(text)` keeps its name and returns `services.current().clipboard.copy(text)`.

- [ ] **Step 1: Write the failing tests**

```python
"""The clipboard behind a port (spec 2026-12-04-plan-as-steps §5.4): copy a prompt, or say it could not."""
from __future__ import annotations

import importlib
import sys


def clip():
    return importlib.import_module("lib.adapters.system.clipboard")


def test_with_no_clipboard_tool_copy_says_no(kit, monkeypatch):
    monkeypatch.setattr(clip(), "_command", lambda: None)
    assert clip().copy("hola") is False


def test_copy_sends_the_text_to_the_tool(kit, monkeypatch, tmp_path):
    out = tmp_path / "clip.bin"
    script = f"import sys; open({str(out)!r}, 'wb').write(sys.stdin.buffer.read())"
    monkeypatch.setattr(clip(), "_command", lambda: [sys.executable, "-c", script])
    assert clip().copy("ñandú 🦐") is True
    assert out.read_bytes() == "ñandú 🦐".encode("utf-16le" if clip().IS_WIN else "utf-8")


def test_a_tool_that_fails_is_a_no(kit, monkeypatch):
    monkeypatch.setattr(clip(), "_command", lambda: [sys.executable, "-c", "raise SystemExit(1)"])
    assert clip().copy("x") is False


def test_the_wizard_copies_through_the_service(kit, monkeypatch):
    monkeypatch.setattr("lib.adapters.system.clipboard.copy", lambda text: text == "x")
    assert kit.wizard.copy_clipboard("x") is True
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_clipboard.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'lib.adapters.system.clipboard'`.

- [ ] **Step 3: Implement the port, the adapter, the field, the provider and the wizard's delegate**

Remove `copy_clipboard`'s old body from `wizard.py`. If `wizard.py` no longer uses `subprocess` elsewhere, leave the
import alone anyway: other functions use it.

- [ ] **Step 4: Run the tests and the services checks**

Run: `uv run pytest tests/test_clipboard.py tests/test_services.py tests/test_architecture.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/ports/clipboard.py .camarones/lib/adapters/system/clipboard.py .camarones/lib/app/services.py .camarones/lib/bootstrap.py .camarones/lib/wizard.py tests/test_clipboard.py
git commit -m "refactor(app): the clipboard is a port the wizard and the CLI share"
```

### Task 8: `camaron next`, and `plan skip|restore|modules`

**Files:**
- Create: `lib/interfaces/cli/commands/steps.py`
- Modify: `lib/interfaces/cli/commands/generate.py` (`cmd_plan`, `Plan.configure`), `lib/interfaces/cli/registry.py`
  (`ORDER`: `"next"` right before `"plan"`), `lib/interfaces/cli/help_text.py`, `desktop/renderer/src/i18n.js`,
  `desktop/renderer-build/` (rebuilt), `tests/snapshots/cli.json`, `docs/research/cli-triage.md`
- Test: `tests/test_next_cli.py`

**Interfaces:**
- Consumes: Task 6's `listing`, `modules`, `step_prompt`, `lang_of`; Task 4's `skip`, `restore`; Task 3's
  `set_modules`; Task 7's `cli.services.clipboard.copy`; `step_rules.MODULES`, `LOCKED`.
- Produces:
  - `@command("next", "cli", "generate", es="Los pasos del plan y el prompt para tu agente", en="The plan's steps and
    the prompt for your agent")`, options: `--all` (store_true), `--json` (store_true), `--prompt` (`nargs="?"`,
    `const="next"`, `metavar="ID|all"`), `--lang` (`choices=["es", "en"]`, default `None`).
  - `plan` gains the actions `skip`, `restore`, `modules` and the options `--on` and `--off` (`nargs="*"`).

Behaviour of `next`:
- It runs `plan.sync()` first only when `plan.PLAN` does not exist, as `cmd_plan` does. `lang = lang_of(args.lang)`.
- **No option:** `Progress: <done> of <total> steps done` plus `` · <n> skipped`` when there are any. Then `Ready:` and
  up to five steps in state `doing` or `ready`: `  <n>. <id:<28> <title>`, plus `  [in progress]` for `doing`, and
  under each `     <how>`. Then a blank line and `Everything at once: <cli> next --prompt all`. With nothing ready:
  `Plan complete 🦐` when `done == total`, else `Nothing is ready: the next steps wait for a person.`
- **`--all`:** every step as `  <mark> <id:<28> <title>`, with marks `done ✔`, `doing ▶`, `ready ·`, `waiting …`,
  `approval ⏸`, `blocked ✖`, `skipped —`; a `waiting` step adds `  ← <waits_on joined by ", ">`.
- **`--json`** without `--prompt`: `json.dumps(listing, indent=2, ensure_ascii=False)`.
- **`--prompt X`:** `X == "next"` takes the listing's `next` (none: print `Nothing is ready.` and exit 0). Text is
  `step_prompt(X, lang)`; an unknown id prints `✖ unknown step <X> — see `<cli> next --all`` to stderr and exits 2.
  With `--json` it prints `{"id": X, "text": text}` and never copies. Without it, it prints the text; when
  `sys.stdout.isatty()` and the copy succeeds, it prints `(copied to the clipboard)` to stderr.

Behaviour of the new `plan` actions (inside `cmd_plan`):
- `skip <unit>`: prints `<id> → skipped`, then `Will go ahead without it: <ids>` when there are dependents. A
  `ValueError` or `KeyError` prints `✖ <message>` to stderr and returns 2. Then the checkpoint commit, as `drop` does.
- `restore <unit>`: prints `<id> → todo (restored)`; errors as for skip; then the checkpoint commit.
- `modules [--on M…] [--off M…]`: an id not in `MODULES` prints `✖ unknown module <M> (use: <MODULES joined by ", ">)`;
  a `LOCKED` id in `--off` prints `✖ <M> is always on`; both return 2. With changes it calls `set_modules` then
  `plan.sync()`. It then prints one line per module, `  <on|off> <id:<13> <name:<24> <done>/<steps>`, plus
  `  (always on)` for a locked one; `--json` prints the list instead.

- [ ] **Step 1: Write the failing tests**

```python
"""`camaron next` and `plan skip|restore|modules` (spec 2026-12-04-plan-as-steps §6.1)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys


def cli(kit, *args):
    env = {**os.environ, "CAMARONES_ROOT": str(kit.root)}
    return subprocess.run([sys.executable, str(kit.kit_dir / "camarones.py"), *args], env=env, capture_output=True,
                          text=True, encoding="utf-8")


def test_next_lists_progress_and_the_ready_steps(wired):
    r = cli(wired, "next", "--lang", "en")
    assert r.returncode == 0, r.stderr
    cmd = wired.common.cli_cmd()
    assert r.stdout.startswith("Progress: 0 of ")
    assert f"{cmd} setup" in r.stdout and f"Everything at once: {cmd} next --prompt all" in r.stdout


def test_next_all_marks_every_step(wired):
    r = cli(wired, "next", "--all", "--lang", "en")
    assert re.search(r"… discovery:api\s+.*← setup", r.stdout)


def test_next_json_has_the_listing_shape(wired):
    body = json.loads(cli(wired, "next", "--json").stdout)
    assert set(body) == {"progress", "modules", "next", "steps"}
    assert set(body["steps"][0]) == {"id", "title", "phase", "module", "kind", "state", "waits_on", "how", "last_note"}


def test_next_prompt_prints_without_a_clipboard_tool(wired):
    r = cli(wired, "next", "--prompt", "domain", "--lang", "en")
    assert r.returncode == 0 and "Camarón session — unit `domain`" in r.stdout


def test_next_prompt_all_prints_the_loop(wired):
    assert cli(wired, "next", "--prompt", "all", "--lang", "en").stdout.startswith(
        "You are documenting this project with Camarón.")


def test_next_prompt_json_wraps_the_text(wired):
    body = json.loads(cli(wired, "next", "--prompt", "all", "--json").stdout)
    assert set(body) == {"id", "text"} and body["id"] == "all"


def test_an_unknown_step_is_an_error(wired):
    r = cli(wired, "next", "--prompt", "nope")
    assert r.returncode == 2 and "nope" in r.stderr


def test_plan_skip_and_restore(wired):
    cli(wired, "plan", "sync")
    r = cli(wired, "plan", "skip", "discovery-cross")
    assert r.returncode == 0 and "discovery-cross → skipped" in r.stdout and "domain" in r.stdout
    assert "discovery-cross → todo (restored)" in cli(wired, "plan", "restore", "discovery-cross").stdout
    assert cli(wired, "plan", "restore", "discovery-cross").returncode == 2


def test_plan_modules_lists_and_switches(wired):
    cli(wired, "plan", "sync")
    r = cli(wired, "plan", "modules", "--off", "wikis", "flows")
    assert r.returncode == 0 and re.search(r"off\s+wikis", r.stdout) and re.search(r"on\s+discover", r.stdout)
    assert "(always on)" in r.stdout
    bad = cli(wired, "plan", "modules", "--off", "discover")
    assert bad.returncode == 2 and "discover is always on" in bad.stderr
    assert cli(wired, "plan", "modules", "--on", "nope").returncode == 2
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_next_cli.py -q`
Expected: FAIL (`invalid choice: 'next'`, and `plan` rejects `skip`).

- [ ] **Step 3: Implement the command, the `plan` actions, `ORDER` and the help lines**

`help_text.py`: the `plan [sync|next|…]` line lists `skip|restore|modules` too, and add these three lines after the
`plan approve` entry, aligned with their neighbours:
```
  next [--all] [--json] [--prompt [ID|all]] [--lang es|en]   the plan's steps; --prompt prints (and copies) a step's prompt for your agent
  plan skip|restore UNIT     leave a step out (it counts as done for the next ones), or bring it back
  plan modules [--on M…] [--off M…]   list the plan's modules, or turn them on and off
```

- [ ] **Step 4: Label the new arguments for the app's forms and rebuild its UI**

In `desktop/renderer/src/i18n.js`, next to `'arg.all'` in each language: es `'arg.prompt': 'Prompt de', 'arg.on':
'Encender', 'arg.off': 'Apagar',`; en `'arg.prompt': 'Prompt for', 'arg.on': 'Turn on', 'arg.off': 'Turn off',`.
Run: `cd .camarones/desktop/renderer && npm ci && npm run build`
Expected: the build succeeds; `git status` shows `renderer-build/` changed.

- [ ] **Step 5: Refresh the CLI snapshot and the triage page**

Run: `CAMARONES_UPDATE_SNAPSHOTS=1 uv run pytest tests/test_cli_snapshot.py -q`, then
`uv run --script .camarones/camarones.py catalog --markdown > docs/research/cli-triage.md`
Expected: `git diff tests/snapshots/cli.json` shows only the `next` command and the `plan` choices and options.

- [ ] **Step 6: Run the tests**

Run: `uv run pytest tests/test_next_cli.py tests/test_cli_snapshot.py tests/test_catalog.py tests/test_cli_main.py -q`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add .camarones/lib/interfaces/cli .camarones/desktop/renderer/src/i18n.js .camarones/desktop/renderer-build tests/test_next_cli.py tests/snapshots/cli.json docs/research/cli-triage.md
git commit -m "feat(cli): camaron next lists the steps and hands any agent its prompt; plan skip, restore and modules"
```

### Task 9: The app's routes for steps and prompts

**Files:**
- Create: `lib/interfaces/http/routes/steps.py`
- Modify: `tests/snapshots/routes.json`, `tests/test_http_router.py` (the `AREA` map)
- Test: `tests/test_steps_routes.py`

**Interfaces:**
- Consumes: Task 6's `listing`, `step_prompt`; `ui_lang` from `lib.interfaces.http.routes.machine`.
- Produces:
  - `GET /api/app/steps` (`access=Access.APP`): `json_response(steps.listing(ui_lang(req.query.get("lang", ""))))`.
  - `GET /api/app/steps/{unit}/prompt` (`access=Access.APP`): `{"text": step_prompt(req.params["unit"], lang)}`; a
    `KeyError` answers `json_response({"error": f"unknown step {unit}"}, 404)`. `all` is handled by `step_prompt`, so
    there is one route, not two.
  - `routes.json` gains `{"method": "GET", "path": "/api/app/steps", "access": "app"}` and
    `{"method": "GET", "path": "/api/app/steps/setup/prompt", "access": "app"}`, in the file's sorted order.
  - `AREA.update(dict.fromkeys([("GET", "/api/app/steps"), ("GET", "/api/app/steps/setup/prompt")], "steps"))`,
    after the `repos` line.

- [ ] **Step 1: Write the failing tests**

Copy the `app` fixture, `TOKEN` and the `get` helper from `tests/test_app_summary.py` as they are (the fixture binds
the loopback address that file uses). Then:

```python
import importlib


def steps():
    return importlib.import_module("lib.app.steps")


def test_the_app_reads_the_steps_with_its_token(wired, app):
    wired.plan.sync()
    code, body = get(app + "/api/app/steps?lang=en")
    assert code == 200 and body == steps().listing("en")
    assert get(app + "/api/app/steps", token=None)[0] == 403


def test_the_app_reads_a_steps_prompt(wired, app):
    wired.plan.sync()
    code, body = get(app + "/api/app/steps/domain/prompt?lang=en")
    assert code == 200 and body == {"text": wired.plan.prompt("domain", lang="en")}
    assert get(app + "/api/app/steps/all/prompt?lang=es")[1] == {"text": steps().loop_prompt("es")}
    assert get(app + "/api/app/steps/nope/prompt")[0] == 404
    assert get(app + "/api/app/steps/domain/prompt", token=None)[0] == 403


def test_a_unit_id_with_a_colon_reaches_its_prompt(wired, app):
    wired.plan.sync()
    code, body = get(app + "/api/app/steps/discovery%3Aapi/prompt?lang=en")
    assert code == 200 and "unit `discovery:api`" in body["text"]
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_steps_routes.py -q`
Expected: FAIL with 404 on `/api/app/steps`.

- [ ] **Step 3: Implement the routes, the snapshot rows and the area entries**

- [ ] **Step 4: Run the tests and the router checks**

Run: `uv run pytest tests/test_steps_routes.py tests/test_http_router.py tests/test_routes_snapshot.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/interfaces/http/routes/steps.py tests/test_steps_routes.py tests/snapshots/routes.json tests/test_http_router.py
git commit -m "feat(app): routes for the plan's steps and a step's prompt, behind the app token"
```

### Task 10: The wizard: copy first, copy everything, skip, modules

**Files:**
- Modify: `lib/wizard.py` (`T` es and en; `menu_sections`; `do_next`, lines 1644-1659; `launch_agent`, lines
  1870-1886; a new `do_modules`)
- Test: `tests/test_wizard_steps.py`

**Interfaces:**
- Consumes: Task 6's `loop_prompt`, `modules`; Task 4's `skip`; Task 3's `set_modules`; `copy_clipboard`.
- Produces:
  - `launch_agent`: the `copy` choice comes first. The default is the last agent when it is still on PATH, else
    `"copy"`.
  - `do_next`: after the ready units, `Choice(t("copy_all"), "copy_all")` and `Choice(t("skip_step"), "skip")`, both
    whenever something is ready. `copy_all` copies `loop_prompt(self.lang)` with the module's `copy_clipboard`, writes it with
    `agent_sessions.write_prompt`, says `copied` or `saved_prompt`, shows it in a `Panel` and pauses. `skip` asks
    `t("skip_pick")` over the ready units (value: the id), calls `plan.skip`, says `skipped_ok`, adds `skip_deps` when
    there are dependents, and pauses.
  - `do_modules`: a `chk` over every module that `modules(self.lang)` lists. A locked one is
    `Choice(t("mod_locked", name=…), id, checked=True, disabled=t("mod_always"))`; the others are `checked=on`. The
    answer turns each unlocked module on when picked and off when not, through `set_modules`, then `plan.sync()`,
    says `mod_saved` with the number of steps, and pauses. `None` changes nothing.
  - `menu_sections()["s_docs"]` gains `"modules"` after `"redo"`.
  - New `T` keys, es / en:
    - `copy_all`: `📋 Copiar el prompt para todo (tu agente sigue solo)` / `📋 Copy the prompt for everything (your agent goes on its own)`
    - `skip_step`: `⏭ Saltar un paso` / `⏭ Skip a step`
    - `skip_pick`: `¿Qué paso saltas? Contará como hecho para los siguientes.` / `Which step do you skip? It counts as done for the next ones.`
    - `skipped_ok`: `{u} saltado. Lo recuperas con {cli} plan restore {u}.` / `{u} skipped. Bring it back with {cli} plan restore {u}.`
    - `skip_deps`: `Seguirán sin él: {deps}` / `These go ahead without it: {deps}`
    - `m_modules`: `🧩 Módulos del plan` / `🧩 Plan modules`
    - `mod_q`: `¿Qué partes del plan quieres? Las apagadas salen de la lista.` / `Which parts of the plan do you want? The ones off leave the list.`
    - `mod_locked`: `{name}` / `{name}`
    - `mod_always`: `siempre` / `always on`
    - `mod_saved`: `Plan actualizado: {n} pasos.` / `Plan updated: {n} steps.`
    - `s_short["modules"]`: `módulos` / `modules`

The spec puts a modules screen in setup "after the profile". The wizard picks no profile (install and the desktop
onboarding do), so the screen lives in the Plan section instead. Record this in the commit body.

- [ ] **Step 1: Write the failing tests**

```python
"""The wizard's side of the plan as steps (spec 2026-12-04-plan-as-steps §6.4)."""
from __future__ import annotations

import importlib

from questionary import Separator


def values(choices):
    return [c.value for c in choices if not isinstance(c, Separator)]


def test_the_agent_list_offers_copy_first(kit, monkeypatch):
    W, shown = kit.wizard.W, []
    monkeypatch.setattr(W, "sel", lambda self, msg, choices, back=True, default=None: shown.append(
        (values(choices), default)))
    W().launch_agent("text", uid="domain")
    assert shown[0][0][0] == "copy" and shown[0][1] == "copy"


def test_next_offers_the_prompt_for_everything(kit, monkeypatch):
    kit.plan.sync()
    W, shown, copied = kit.wizard.W, [], []
    monkeypatch.setattr(W, "sel", lambda self, msg, choices, back=True, default=None: shown.append(values(choices))
                        or "copy_all")
    monkeypatch.setattr(W, "pause", lambda self: None)
    monkeypatch.setattr(kit.wizard, "copy_clipboard", lambda text: copied.append(text) or True)
    w = W()
    w.do_next()
    assert "copy_all" in shown[0] and "skip" in shown[0]
    assert copied == [importlib.import_module("lib.app.steps").loop_prompt(w.lang)]


def test_next_can_skip_a_step(kit, monkeypatch):
    kit.plan.sync()
    answers = iter(["skip", "setup"])
    monkeypatch.setattr(kit.wizard.W, "sel", lambda self, msg, choices, back=True, default=None: next(answers))
    monkeypatch.setattr(kit.wizard.W, "pause", lambda self: None)
    kit.wizard.W().do_next()
    u = kit.plan.get(kit.plan.load(), "setup")
    assert (u["status"], u["notes"]) == ("dropped", kit.plan.SKIPPED)


def test_the_modules_screen_turns_modules_off(kit, monkeypatch):
    kit.plan.sync()
    rules = importlib.import_module("lib.domain.plan.steps")
    keep = [m for m in rules.MODULES if m not in ("interviews", *rules.LOCKED)]
    monkeypatch.setattr(kit.wizard.W, "chk", lambda self, msg, choices: keep)
    monkeypatch.setattr(kit.wizard.W, "pause", lambda self: None)
    kit.wizard.W().do_modules()
    assert kit.services.workspace.modules()["interviews"] is False
    assert kit.plan.get(kit.plan.load(), "interview-context")["notes"] == kit.plan.MODULE_OFF
```

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_wizard_steps.py -q`
Expected: FAIL (`copy` is last; no `copy_all`; no `do_modules`).

- [ ] **Step 3: Implement the four changes and the strings**

- [ ] **Step 4: Run the wizard suites**

Run: `uv run pytest tests/test_wizard_steps.py tests/test_wizard.py -q`
Expected: PASS, including `test_main_menu_is_short_and_reaches_every_action`.

- [ ] **Step 5: Commit**

```bash
git add .camarones/lib/wizard.py tests/test_wizard_steps.py
git commit -m "feat(wizard): copy the prompt first, copy one for everything, skip a step, choose the plan's modules"
```

### Task 11: Docs, the playbook and the version

**Files:**
- Modify: `README.md` (badge line 11; the "El día a día" table, lines 254-260, and a paragraph after it),
  `templates/docs/guides/using.md` and `templates/docs/i18n/es/guides/using.md` ("A normal day"),
  `templates/docs/guides/internals.md` and its es twin (after the `POST /api/app/cmd` paragraph),
  `templates/docs/guides/tutorial.md` and its es twin (the command list), `lib/tutorial.py` and `TUTORIAL.md`,
  `PLAYBOOK.md` (Session protocol step 6), `templates/AGENTS.md` (Documentation sessions, step 1), `lib/common.py`
  (`VERSIONS["kit"]`)
- Test: the existing `tests/test_guide.py`, `tests/test_wizard.py`

Each text below is exact. Write each es twin with the same structure and markers as its en original.

- [ ] **Step 1: The README**

Row 1's terminal cell becomes `` `camaron next` (o `camaron plan next`) ``. Row 2's terminal cell becomes
`` el asistente → 🦐 Siguiente paso, o `camaron next --prompt <paso>` para copiar su prompt ``. After the table, add:

> **Pasos opcionales.** Cada unidad del plan es un paso. `camaron next --prompt all` copia un único prompt: tu agente
> hace los pasos listos uno tras otro y se para donde hace falta una persona. Si un paso no te sirve,
> `camaron plan skip <paso>` lo deja fuera y cuenta como hecho para los siguientes; `camaron plan restore` lo
> recupera. `camaron plan modules --off wikis` quita partes enteras del plan.

The badge reads `version-4.99.0` and `Versión 4.99.0`.

- [ ] **Step 2: The using guide, en and es**

Item 1 of "A normal day" becomes: `1. **See the next step** — the app's **Summary**, or `camaron next` (the steps and
their commands).` Add to the end of item 2: `In a terminal, `camaron next --prompt <step>` prints that step's prompt
and copies it, for any agent.` After the list's closing paragraph, add:

> **Hand everything to your agent.** `camaron next --prompt all` copies one prompt: the agent works through the ready
> steps and stops where a person is needed. **Leave out what you do not need:** `camaron plan skip <step>` counts the
> step as done for the ones after it, and `camaron plan restore` brings it back. `camaron plan modules --off <module>`
> leaves out a whole part, such as wikis or translation.

- [ ] **Step 3: The internals guide, en and es**

After the `POST /api/app/cmd` paragraph, add: `` `GET /api/app/steps` lists the plan's steps, as `camaron next --json`
prints them. `GET /api/app/steps/<id>/prompt` returns one step's prompt, and `all` returns the loop prompt. ``

- [ ] **Step 4: The tutorial**

In both `templates/docs/guides/tutorial.md` lists of commands, add `next [--prompt <unit>|all]` after `plan next`, and
`plan skip|restore|modules` after it. In `lib/tutorial.py`, append to the es paragraph that holds "Cada vez que eliges
«🦐 Siguiente paso»": ` Si prefieres tu propio agente, «📋 Copiar el prompt» te lo deja en el portapapeles, y
`camaron next --prompt all` le pasa todo el plan.` Append to the en paragraph that holds "Every “🦐 Next step” opens a
session": ` If you prefer your own agent, “📋 Copy the prompt” puts it on your clipboard, and `camaron next --prompt all`
hands it the whole plan.` Regenerate `TUTORIAL.md` with the command in AGENTS.md §5.1.

- [ ] **Step 5: The playbook and the agents template**

In `PLAYBOOK.md`, step 6's first two sentences become: `6. **Ask what next.** Show `CLI next` (the ready steps) and
ask the user which one — in Claude Code with AskUserQuestion (options = steps + "stop here"), in Codex as a numbered
list. Recommend a **new session** after heavy units (discovery, repo-wiki, flows): the user copies the next step's
prompt (`CLI next --prompt <id>`) into it. A session started from the loop prompt (`CLI next --prompt all`) skips this
question and takes the next ready agent step itself.` The Autopilot sentences after them stay. In
`templates/AGENTS.md`, step 1's `{{CLI}} plan next` becomes `{{CLI}} next`.

- [ ] **Step 6: The version**

`VERSIONS["kit"]` → `"4.99.0"`.

- [ ] **Step 7: Run the full suite**

Run: `uv run pytest -n auto -q`
Expected: every test passes (the e2e ones are not run).

- [ ] **Step 8: Commit**

```bash
git add README.md .camarones/templates .camarones/lib/tutorial.py .camarones/TUTORIAL.md .camarones/PLAYBOOK.md .camarones/lib/common.py
git commit -m "docs(plan): steps, the loop prompt, skip and modules in the README, guides, tutorial and playbook (kit 4.99.0)"
```

The commit body says: templates are copied once, so existing projects keep their `AGENTS.md`, guides and tutorial;
`plan next` still works there.

### Task 12: End-to-end check in the sandbox

**Files:** none changed.

- [ ] **Step 1: List the steps and print the loop prompt**

Run: `uv run scripts/sandbox.py cli next` then `uv run scripts/sandbox.py cli next --prompt all --lang en`
Expected: the progress line, ready steps with their commands, then the loop prompt text. If the sandbox is missing,
`uv run scripts/sandbox.py reset` creates it (first run clones from GitHub); say so in the ledger.

- [ ] **Step 2: Skip, restore and modules**

Run: `uv run scripts/sandbox.py cli plan modules --off wikis`, `… cli next --all`, `… cli plan modules --on wikis`,
`… cli plan skip i18n`, `… cli plan restore i18n`
Expected: wikis' steps leave `next --all` and come back; skip and restore print their lines.

- [ ] **Step 3: Record the outputs in the ledger and reset the sandbox**

Run: `uv run scripts/sandbox.py reset`
Expected: the sandbox is back to its pinned state.
