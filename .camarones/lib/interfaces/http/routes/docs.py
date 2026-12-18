"""The docs area of the API: the index, a page (read, write, create, confirm, comment), search, Ask and its AI answer,
the checks and the review requests. A save names the version of the page it was made from (`sha`) and a confirm the
body the person read (`body_sha`): a page that changed since is a 409 carrying the version it has now, and so is a write
that waited too long for another writer of that page (`app/doc_edit.py`, `app/doc_review.py`)."""
from __future__ import annotations

import threading
import time
from collections.abc import Callable
from pathlib import Path

from lib import plan, sourcelinks, usage
from lib.app import portal_views
from lib.app.portal_views import doc_file, read, status, tree
from lib.core.locks import LockBusy
from lib.core.paths import ROOT
from lib.core.process import out
from lib.interfaces.http.messages import Request, Response, json_response
from lib.interfaces.http.router import Access, route
from lib.domain.docs import frontmatter, page_outline
from lib.domain.docs.page_versions import PageConflict
from lib.app import services


def api_ask(question: str) -> dict:
    """Ask the docs (R34): the sections that best answer a question, each with its citation, trust and freshness.
    No model: the same retrieval as the MCP `ask`, through the same freshness gate."""
    from lib.harness import freshness
    hits = services.current().search.search(question, 20) if question.strip() else []
    usage.record("portal:ask", channel="human", hit=bool(hits), query=question)
    rows, out = {r["path"]: r for r in services.current().doc_status.collect()}, []
    for h in hits:
        r = rows.get(h["path"], {})
        ok, notice = freshness.gate(h["path"], r.get("trust", "draft"), r.get("freshness"))
        f = services.current().docs.find_page(h["path"])
        if not f:
            continue
        body = frontmatter.split_fm(f.read_text(encoding="utf-8"))[1]
        found = page_outline.section_text(body, h["section"]) if h.get("section") else None
        tldr = page_outline.tldr(body)
        whole = body.replace(tldr, "", 1) if tldr else body              # the portal shows the TL;DR above the text
        out.append({"cite": h["path"] + (f"#{h['section']}" if found else ""), "title": h["title"],
                    "trust": r.get("trust"), "fresh": r.get("fresh"), "notice": notice, "withheld_for_agents": not ok,
                    "tldr": tldr, "text": found[1] if found else whole.strip()[:3000]})
        if len(out) >= 3:
            break
    from lib import answers
    readable = any(not s["withheld_for_agents"] for s in out)          # the AI only reads what agents may read
    return {"question": question, "sections": out, "ai": answers.runner() if readable else None}


BLOCKS_TTL = 30.0                                   # seconds: code changes show up in the badges within this long
BLOCKS_WAIT = 1.0                                   # seconds a page waits for its badges: then it opens without them
_blocks_cache: dict[tuple, tuple[float, list[dict]]] = {}
_blocks_running: dict[tuple, dict] = {}             # page version -> its scan: {got, done}
_blocks_lock = threading.Lock()                     # the server is threaded: one prune at a time


def _compute_blocks(text: str) -> list[dict]:
    """genblocks' states as they are (a repo not on this machine already leaves the marker to speak), so the badges,
    `check` and `blocks` always agree."""
    from lib import genblocks
    return [{"kind": m["kind"], "repo": m["repo"], "id": m["id"], "state": state}
            for m, state, _ in genblocks.states(text, genblocks.scanner())]


def _blocks(f: Path, text: str) -> list[dict]:
    """The generated blocks of a page and where each stands (the portal's badges). A badge is a bonus: it never stops
    a page from opening (on any failure the markers decide) nor holds it (the first scan of a big project takes half a
    minute: it goes on, and the next read has it), and a scan is reused for a few seconds per page version."""
    if "<!-- generated:" not in text:
        return []
    try:
        key = (str(f), f.stat().st_mtime_ns if f.exists() else 0, len(text))
        hit = _blocks_cache.get(key)
        if hit and time.monotonic() - hit[0] < BLOCKS_TTL:
            return hit[1]
    except Exception:
        return []
    with _blocks_lock:
        job = _blocks_running.get(key)
        if job is None:
            job = _blocks_running[key] = {"got": [], "done": threading.Event()}
            threading.Thread(target=_scan_blocks, args=(key, text, job), daemon=True, name="block badges").start()
    job["done"].wait(BLOCKS_WAIT)
    return job["got"]


def _scan_blocks(key: tuple, text: str, job: dict) -> None:
    try:
        job["got"] = _compute_blocks(text)
        _keep_blocks(key, job["got"])
    except Exception:
        pass                                        # no badges: the markers decide
    finally:
        with _blocks_lock:
            _blocks_running.pop(key, None)
        job["done"].set()


def _keep_blocks(key: tuple, got: list[dict]) -> None:
    try:
        with _blocks_lock:
            now = time.monotonic()
            for k, (at, _) in list(_blocks_cache.items()):
                if now - at >= BLOCKS_TTL:
                    _blocks_cache.pop(k, None)
            _blocks_cache[key] = (now, got)
    except Exception:
        pass                                        # a cache that could not be tidied still serves this page


def api_doc(q: dict) -> dict:
    """A page the reader opened (`track`), not the extra reads the UI does for fallbacks and the home page."""
    d = read(q["path"], q.get("lang", ""))
    d["blocks"] = _blocks(doc_file(q["path"], q.get("lang", "")), d["raw"])
    sourcelinks.with_files(d["sourceInfo"])        # this machine's portal: the reader's editor opens the file
    d["decisions"] = portal_views.covering(q["path"])   # the accepted ADRs that cover this page
    if q.get("track"):
        usage.record("portal:doc", channel="human", page=q["path"])
    return d


def api_search(q: dict) -> list[dict]:
    """Only full searches (`track`) count: the palette searches on every keystroke."""
    hits = services.current().search.search(q.get("q", ""))
    if q.get("track"):
        usage.record("portal:search", channel="human", hit=bool(hits), query=q.get("q", ""))
    return hits


BUSY = "another change to this page is being saved: try again"


def write(path: str, raw: str, lang: str = "", sha: str | None = None) -> dict:
    services.current().doc_edit.save(doc_file(path, lang), raw, sha)
    return read(path, lang)


def create(path: str, title: str) -> dict:
    return read(services.current().doc_edit.create(path, title))


def _version(b: dict, key: str) -> str | None:
    """The version a write names, or None when the client named none (then nothing is compared)."""
    v = b.get(key)
    if v is not None and not isinstance(v, str):
        raise ValueError(f"{key} must be text")
    return v or None


def _written(answer: Callable[[], dict], now: Callable[[], dict] | None = None) -> Response:
    """A page write's answer: the page as it is now, or 409 when it changed underneath (with the version it has, so the
    portal can reload or save over it, plus what `now` says of the page) or another writer of the page held it too
    long."""
    try:
        return json_response(answer())
    except PageConflict as e:
        return json_response({"error": str(e), e.field: e.now, **(now() if now else {})}, 409)
    except LockBusy:
        return json_response({"error": BUSY}, 409)


def _confirmation_now(path: str, lang: str) -> dict:
    """A refused save also says whether the page carries a confirmation now: saving over it would drop it, and the
    editor says so."""
    f = doc_file(path, lang)
    fm = frontmatter.split_fm(f.read_text(encoding="utf-8"))[0] if f.exists() else {}
    return {"confirmed": fm.get("x-confirmed") or None}


@route("GET", "/api/tree")
def get_tree(req: Request) -> Response:
    return json_response(tree())


@route("GET", "/api/doc")
def get_doc(req: Request) -> Response:
    return json_response(api_doc(req.query))


@route("POST", "/api/doc")
def post_doc(req: Request) -> Response:
    b = req.body
    return _written(lambda: write(b["path"], b["raw"], b.get("lang", ""), _version(b, "sha")),
                    lambda: _confirmation_now(b["path"], b.get("lang", "")))


@route("POST", "/api/new")
def post_new(req: Request) -> Response:
    return _written(lambda: create(req.body["path"], req.body["title"]))


@route("POST", "/api/confirm")
def post_confirm(req: Request) -> Response:
    b = req.body

    def confirm() -> dict:
        req.services.doc_review.confirm([str(doc_file(b["path"], b.get("lang", "")))], req.by, _version(b, "body_sha"))
        return read(b["path"], b.get("lang", ""))
    return _written(confirm)


@route("POST", "/api/feedback")
def post_feedback(req: Request) -> Response:
    from lib import review
    b = req.body
    review.comment(b["path"], b["text"], req.by, b.get("slug", ""), b.get("snippet", ""))
    plan.ensure("review-fixes", "review-fixes")
    return json_response(read(b["path"]))


@route("GET", "/api/search")
def get_search(req: Request) -> Response:
    return json_response(api_search(req.query))


@route("GET", "/api/check")
def get_check(req: Request) -> Response:
    return json_response(dict(zip(("errors", "warnings"), req.services.doc_status.check())))


@route("GET", "/api/status")
def get_status(req: Request) -> Response:
    return json_response(status(check=req.query.get("check") != "0"))


@route("GET", "/api/ask")
def get_ask(req: Request) -> Response:
    return json_response(api_ask(req.query.get("q", "")))


@route("POST", "/api/ask/answer", access=Access.APP)
def post_ask_answer(req: Request) -> Response:
    from lib import answers
    return json_response(answers.answer(str(req.body.get("q", ""))))


@route("GET", "/api/reviews")
def get_reviews(req: Request) -> Response:
    from lib import review
    return json_response(review.open_requests())


@route("POST", "/api/review/decide")
def post_review_decide(req: Request) -> Response:
    from lib import review
    b = req.body
    return json_response(review.decide(b["id"], b["decision"], req.by, b.get("comments", "")))


@route("POST", "/api/commit")
def post_commit(req: Request) -> Response:
    req.services.llms.llms()
    ok = req.services.share.checkpoint_commit(req.body.get("message") or "docs edited in the portal")
    return json_response({"committed": ok, "head": out(["git", "log", "-1", "--format=%h %s"], cwd=ROOT)})
