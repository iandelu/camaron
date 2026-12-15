"""The composition root: picks each port's adapter and each use-case module, builds the process's Services and installs
them. A process entry calls build() once: lib.interfaces.cli.main (every camarones.py run), the kit code that
lib.harness.integrate runs in a unit's tree, and the tests' load_kit. A provider imports its module inside the
function, so a command that reads no service imports none of them."""
from __future__ import annotations

from collections.abc import Callable

from lib.app import services
from lib.app.services import Services


def _launcher() -> object:
    from lib.adapters.system import os_open
    return os_open


def _diagrams() -> object:
    from lib.adapters import likec4
    return likec4


def _links() -> object:
    from lib.adapters import fs_links
    return fs_links


def _agent_config() -> object:
    from lib.adapters import agent_config
    return agent_config


def _toolchain() -> object:
    from lib.adapters import prereqs
    return prereqs


def _code() -> object:
    from lib.adapters import graphify
    return graphify


def _arch_scan() -> object:
    from lib import quickarch
    return quickarch


def _repo_facts() -> object:
    from lib.adapters import repo_facts
    return repo_facts


def _wiki_engine() -> object:
    from lib.adapters import openwiki
    return openwiki


def _containers() -> object:
    from lib.adapters import docker
    return docker


def _vcs() -> object:
    from lib.adapters.git import checkpoint
    return checkpoint


def _components() -> object:
    from lib.app import components
    return components


def _templates() -> object:
    from lib.app import templates
    return templates


def _viewers() -> object:
    from lib.app import viewers
    return viewers


def _setup() -> object:
    from lib.app import setup
    return setup


def _share() -> object:
    from lib.app import share
    return share


def _catchup() -> object:
    from lib.app import catchup
    return catchup


def _wiki() -> object:
    from lib.app import wiki
    return wiki


def _portal() -> object:
    from lib.app import portal
    return portal


def _export_site() -> object:
    from lib.app import export_site
    return export_site


def _workspace() -> object:
    from lib.adapters.stores import workspace
    return workspace


def _repos() -> object:
    from lib.adapters.git import repos
    return repos


def _git_history() -> object:
    from lib.adapters.git import log
    return log


def _doc_state() -> object:
    from lib.adapters.stores import doc_state
    return doc_state


def _docs() -> object:
    from lib.adapters.stores import doc_store
    return doc_store


def _vendor() -> object:
    from lib.adapters import npm_vendor
    return npm_vendor


def _doc_status() -> object:
    from lib.app import doc_status
    return doc_status


def _llms() -> object:
    from lib.app import llms
    return llms


def _doc_review() -> object:
    from lib.app import doc_review
    return doc_review


def _doc_edit() -> object:
    from lib.app import doc_edit
    return doc_edit


def _translations() -> object:
    from lib.app import translations
    return translations


def _guard() -> object:
    from lib.adapters import guard
    return guard


def _guard_gate() -> object:
    from lib.adapters import guard_gate
    return guard_gate


def _worktrees() -> object:
    from lib.harness import worktrees
    return worktrees


def _search() -> object:
    from lib.app import search
    return search


def _insights() -> object:
    from lib.app import insights
    return insights


def _insights_query() -> object:
    from lib.app import insights_query
    return insights_query


PROVIDERS: dict[str, Callable[[], object]] = {
    "launcher": _launcher,
    "diagrams": _diagrams,
    "links": _links,
    "agent_config": _agent_config,
    "toolchain": _toolchain,
    "code": _code,
    "arch_scan": _arch_scan,
    "wiki_engine": _wiki_engine,
    "containers": _containers,
    "vcs": _vcs,
    "components": _components,
    "templates": _templates,
    "viewers": _viewers,
    "setup": _setup,
    "share": _share,
    "catchup": _catchup,
    "wiki": _wiki,
    "portal": _portal,
    "export_site": _export_site,
    "workspace": _workspace,
    "repos": _repos,
    "git_history": _git_history,
    "repo_facts": _repo_facts,
    "doc_state": _doc_state,
    "docs": _docs,
    "vendor": _vendor,
    "doc_status": _doc_status,
    "llms": _llms,
    "doc_review": _doc_review,
    "doc_edit": _doc_edit,
    "translations": _translations,
    "search": _search,
    "insights": _insights,
    "insights_query": _insights_query,
    "worktrees": _worktrees,
    "guard": _guard,
    "guard_gate": _guard_gate,
}


def build(**overrides: object) -> Services:
    """The process's services, installed. An override replaces one field (a test passes a fake)."""
    declared = services.fields()
    unknown = sorted(set(overrides) - declared)
    if unknown:
        raise TypeError(f"unknown service: {', '.join(unknown)}")
    missing = sorted(declared - set(PROVIDERS))
    if missing:
        raise RuntimeError(f"no provider for {', '.join(missing)}")
    given = {name: (lambda value=value: value) for name, value in overrides.items()}
    return services.install(Services({**PROVIDERS, **given}))
