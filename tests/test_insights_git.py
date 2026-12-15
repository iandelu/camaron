import shutil
import subprocess

import pytest

from fixtures.builder import git
from fixtures.insights import commit, history

A = "src/main/java/a/A.java"


def test_git_log_settings_in_the_repo_do_not_break_the_reading(kit):
    history(kit.ws / "api")
    git(kit.ws / "api", "config", "--local", "log.showSignature", "true")
    commits = kit.services.git_history.log(kit.ws / "api", 0)
    assert len(commits) == 13 and commits[0].subject


def _sign_with_ssh(repo, tmp_path):
    if not shutil.which("ssh-keygen"):
        pytest.skip("ssh-keygen is not installed")
    key = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True, capture_output=True)
    signers = tmp_path / "signers"
    signers.write_text(f"ana@acme.io {key.with_suffix('.pub').read_text(encoding='utf-8')}", encoding="utf-8")
    for k, v in (("gpg.format", "ssh"), ("user.signingkey", str(key)), ("gpg.ssh.allowedSignersFile", str(signers)),
                 ("commit.gpgsign", "true"), ("log.showSignature", "true")):
        git(repo, "config", "--local", k, v)


def test_a_signed_commit_is_read_with_show_signature_on(kit, tmp_path):
    repo = kit.ws / "api"
    _sign_with_ssh(repo, tmp_path)
    try:
        commit(repo, when="2031-03-02T10:00:00Z", files={A: "x\n"}, msg="feat: signed")
        commit(repo, when="2031-03-03T10:00:00Z", files={A: "y\n"}, msg="fix: signed again")
    except subprocess.CalledProcessError:
        pytest.skip("ssh signing does not work here")
    commits = kit.services.git_history.log(repo, 0)
    assert [c.subject for c in commits][:2] == ["fix: signed again", "feat: signed"] and commits[0].files[0].path == A


def test_a_git_failure_raises_with_the_first_error_line(kit, tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    for call in (lambda: kit.services.git_history.head(plain), lambda: kit.services.git_history.log(plain, 0),
                 lambda: kit.services.git_history.tracked(plain)):
        with pytest.raises(RuntimeError, match="^fatal:"):
            call()


def test_head_is_none_only_for_a_repo_with_no_commits(kit):
    (kit.ws / "fresh").mkdir()
    git(kit.ws / "fresh", "init", "-q", "-b", "main")
    assert kit.services.git_history.head(kit.ws / "fresh") is None


def test_head_is_the_committer_time(kit):
    repo = kit.ws / "api"
    commit(repo, when="2031-03-02T10:00:00Z", files={A: "x\n"}, msg="feat: a")
    env = {"GIT_AUTHOR_DATE": "2030-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2031-04-01T00:00:00Z"}
    import os
    git(repo, "commit", "-q", "--allow-empty", "--amend", "--no-edit", "--date=2030-01-01T00:00:00Z",
        env={**os.environ, **env})
    _, at = kit.services.git_history.head(repo)
    from fixtures.insights import epoch
    assert at == epoch("2031-04-01T00:00:00Z")


def test_show_reads_a_file_at_head_and_none_for_a_missing_one(kit):
    repo = kit.ws / "api"
    commit(repo, when="2031-03-02T10:00:00Z", files={"CODEOWNERS": "* @a\n"}, msg="chore: owners")
    (repo / "CODEOWNERS").write_text("* @b\n", encoding="utf-8")
    assert kit.services.git_history.show(repo, "CODEOWNERS") == "* @a\n"
    assert kit.services.git_history.show(repo, "docs/CODEOWNERS") is None


def test_shallow_reports_a_shallow_clone(kit):
    history(kit.ws / "api")
    git(kit.ws, "clone", "-q", "--depth", "1", (kit.ws / "api").as_uri(), "shallow")
    assert kit.services.git_history.shallow(kit.ws / "shallow") is True
    assert kit.services.git_history.shallow(kit.ws / "api") is False


def test_a_log_output_encoding_in_the_repo_config_does_not_garble_names(kit):
    repo = kit.ws / "api"
    git(repo, "config", "--local", "i18n.logOutputEncoding", "ISO-8859-1")
    commit(repo, when="2031-03-02T10:00:00Z", files={A: "x\n"}, msg="feat: a", name="José Peña", email="jose@acme.io")
    assert kit.services.git_history.log(repo, 0)[0].name == "José Peña"


def test_a_since_failure_that_is_not_about_the_flag_is_not_retried(kit, monkeypatch, tmp_path):
    from lib.adapters.git import log as gitlog
    calls = []
    real = gitlog.run

    def fake(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 128, "", "fatal: bad object HEAD\n")

    monkeypatch.setattr(gitlog, "run", fake)
    with pytest.raises(RuntimeError, match="bad object HEAD"):
        gitlog.log(tmp_path, 0)
    assert len(calls) == 1 and real
