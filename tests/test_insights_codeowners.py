from lib.domain.insights import codeowners as co


def test_the_last_matching_rule_wins():
    rules = co.parse("# teams\n* @all\n/src/api/ @api-team\n*.sql @dba\n/src/api/legacy/\n")
    assert co.owners_of("README.md", rules) == ("@all",)
    assert co.owners_of("src/api/A.java", rules) == ("@api-team",)
    assert co.owners_of("db/V1.sql", rules) == ("@dba",)
    assert co.owners_of("src/api/legacy/Old.java", rules) == ()     # a rule with no owners unowns


def test_patterns_follow_gitignore():
    assert co.matches("docs/*.md", "docs/a.md") and not co.matches("docs/*.md", "docs/x/a.md")
    assert co.matches("**/build/", "a/b/build/x.txt") and co.matches("Makefile", "sub/Makefile")
    assert not co.matches("/Makefile", "sub/Makefile")


def test_a_section_line_is_not_a_rule():
    rules = co.parse("[Backend] @be\n/api/ @api\n^[Docs][2]\n*.md @writers\n")
    assert co.owners_of("api/A.java", rules) == ("@api",) and co.owners_of("x.md", rules) == ("@writers",)


def test_no_rule_gives_no_owners():
    assert co.owners_of("a.txt", co.parse("/src/ @dev\n")) == ()


def test_a_star_stays_in_its_folder():
    assert co.matches("/docs/*", "docs/a.md") and not co.matches("/docs/*", "docs/x/a.md")
    assert not co.matches("docs/*", "docs/build-app/troubleshooting.md")


def test_a_folder_owns_everything_below_it():
    for pattern in ("docs", "/src/api", "docs/", "docs/**", "**/build/"):
        path = "src/api/x/A.java" if "api" in pattern else "docs/x/a.md" if "docs" in pattern else "a/build/x/y.txt"
        assert co.matches(pattern, path), pattern


def test_a_backslash_makes_the_next_character_literal():
    rules = co.parse("docs/a\\ b/ @x\n\\#notes.md @y\n")
    assert co.owners_of("docs/a b/f.md", rules) == ("@x",)
    assert co.owners_of("#notes.md", rules) == ("@y",)


def test_a_section_gives_its_owners_to_the_rules_that_list_none():
    rules = co.parse("[Backend] @be\n/api/\n/db/ @dba\n[Docs][2] @writers\n*.md\n")
    assert co.owners_of("api/A.java", rules) == ("@be",)
    assert co.owners_of("db/V1.sql", rules) == ("@dba",)
    assert co.owners_of("README.md", rules) == ("@writers",)


def test_an_optional_section_and_an_approval_count_set_defaults_too():
    rules = co.parse("^[Optional] @opt\n/a/\n[Core][2] @core\n/b/\n")
    assert (co.owners_of("a/x", rules), co.owners_of("b/x", rules)) == (("@opt",), ("@core",))


def test_a_section_line_with_no_owners_clears_the_default():
    rules = co.parse("[Backend] @be\n/api/\n[Misc]\n/tools/\n")
    assert co.owners_of("api/A.java", rules) == ("@be",) and co.owners_of("tools/t.sh", rules) == ()


def test_a_comment_after_a_section_owner_is_not_an_owner():
    rules = co.parse("[Backend] @be # the team\n/api/\n")
    assert co.owners_of("api/A.java", rules) == ("@be",)


def test_more_rules_than_the_cache_used_to_hold_compile_once():
    rules = co.parse("\n".join(f"/svc{i}/ @team{i}" for i in range(1100)))
    co._regex.cache_clear()
    for i in range(50):
        co.owners_of(f"svc{i}/src/F{i}.java", rules)
    assert co._regex.cache_info().misses <= 1100


def test_a_spaced_approval_count_is_not_an_owner():
    rules = co.parse("[Backend] [2] @team\n/api/\n")
    assert co.owners_of("api/A.java", rules) == ("@team",)


def test_a_character_class_pattern_is_a_rule_not_a_section():
    assert co.parse("[Bb]in/ @x\n") == [co.Rule("[Bb]in/", ("@x",))]
