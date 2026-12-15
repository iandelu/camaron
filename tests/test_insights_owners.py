from lib.domain.insights import owners as o
from lib.domain.insights.model import DAY, Commit, FileChange

NOW = 1_950_000_000
SAME = lambda p: p


def edit(path, lines, email, name="Ana Ruiz", days_ago=1):
    return Commit("s", NOW - days_ago * DAY, email, name, "feat: x", (FileChange(path, None, lines, 0),))


def test_two_emails_of_one_person_own_together():
    ident = o.identities([("ana@acme.io", "Ana Ruiz"), ("ana.ruiz@gmail.com", "ANA  Ruíz"), ("bea@acme.io", "Bea Gil")],
                         aliases=())
    assert ident["ana@acme.io"] == ident["ana.ruiz@gmail.com"] == "ana.ruiz@gmail.com"
    owners = o.file_owners([edit("A.java", 40, "ana@acme.io"), edit("A.java", 30, "ana.ruiz@gmail.com"),
                            edit("A.java", 50, "bea@acme.io", "Bea Gil")], NOW, 24, ident, (), SAME)
    assert owners["A.java"] == ("ana.ruiz@gmail.com", 70 / 120)


def test_a_one_word_name_does_not_merge_but_aliases_do():
    people = [("a@x.io", "dev"), ("b@y.io", "dev")]
    assert len(set(o.identities(people, ()).values())) == 2
    assert len(set(o.identities(people, [["a@x.io", "B@y.io"]]).values())) == 1


def test_bots_never_own_and_leave_the_share():
    assert o.is_bot("renovate[bot]", "x@y.io", ()) and o.is_bot("Jenkins", "ci@acme.io", ["jenkins"])
    owners = o.file_owners([edit("A.java", 10, "ana@acme.io"), edit("A.java", 900, "b@x.io", "dependabot[bot]")],
                           NOW, 24, {"ana@acme.io": "ana@acme.io"}, (), SAME)
    assert owners["A.java"] == ("ana@acme.io", 1.0)


def test_a_file_under_half_has_no_owner():
    owners = o.file_owners([edit("A.java", 40, "a@x.io"), edit("A.java", 60, "b@x.io", "Bea Gil"),
                            edit("A.java", 60, "c@x.io", "Cris Paz")], NOW, 24, {}, (), SAME)
    assert owners["A.java"][0] is None


def test_bus_factor_is_the_fewest_owners_holding_more_than_half():
    assert o.bus_factor({"a": "p1", "b": "p1", "c": "p2"}) == 1
    assert o.bus_factor({"a": "p1", "b": "p2", "c": "p3", "d": "p4"}) == 3
    assert o.bus_factor({}) is None
