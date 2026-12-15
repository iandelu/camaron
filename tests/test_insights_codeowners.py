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


def test_gitlab_section_lines_are_skipped():
    rules = co.parse("[Backend] @be\n/api/ @api\n^[Docs][2]\n*.md @writers\n")
    assert co.owners_of("api/A.java", rules) == ("@api",) and co.owners_of("x.md", rules) == ("@writers",)


def test_no_rule_gives_no_owners():
    assert co.owners_of("a.txt", co.parse("/src/ @dev\n")) == ()
