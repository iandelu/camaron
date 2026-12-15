from lib.domain.insights import components as comp
from lib.domain.insights.model import Settings


def test_codemap_still_exports_split_and_is_test():
    from lib import codemap
    from lib.domain.insights import components as comp
    assert codemap.split is comp.split and codemap.is_test is comp.is_test and codemap.CODE_EXT is comp.CODE_EXT


def test_a_multi_module_repo_has_one_component_per_module():
    got = comp.components(["api/src/main/java/com/acme/A.java", "core/src/main/java/com/acme/B.java",
                           "core/src/test/java/com/acme/BTest.java", "src/main/java/com/acme/Root.java"])
    assert got == {"api/src/main/java/com/acme/A.java": "api", "core/src/main/java/com/acme/B.java": "core",
                   "core/src/test/java/com/acme/BTest.java": "core", "src/main/java/com/acme/Root.java": "(root)"}


def test_a_one_module_repo_splits_on_the_first_package_below_the_common_root():
    got = comp.components(["src/main/java/com/acme/games/G.java", "src/main/java/com/acme/games/H.java",
                           "src/main/java/com/acme/export/E.java", "src/main/java/com/acme/App.java",
                           "src/test/java/com/acme/games/GTest.java", "scripts/run.py"])
    assert got["src/main/java/com/acme/games/G.java"] == "games"
    assert got["src/main/java/com/acme/export/E.java"] == "export"
    assert got["src/main/java/com/acme/App.java"] == "(root)"
    assert got["src/test/java/com/acme/games/GTest.java"] == "games"
    assert got["scripts/run.py"] == "(other)"


def test_settings_defaults_and_unknown_keys():
    s = Settings.from_raw({"months": 3, "aliases": [["a@x.io", "b@y.io"]], "health": "off", "nope": 1})
    assert (s.months, s.ownership_months, s.aliases, s.bots) == (3, 24, (("a@x.io", "b@y.io"),), ())
    assert Settings.from_raw(None) == Settings()
