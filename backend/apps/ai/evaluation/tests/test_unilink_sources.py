"""Reading the four public sources, against made-up replies of the same shape."""

import httpx
import pytest

from apps.ai.evaluation import unilink_sources as sources
from apps.ai.evaluation.unilink_sources import Fetcher, SourceError, open_licence, team_hasher, uk_field

hashed = team_hasher(b"made-up salt")


def fetcher(handler):
    return Fetcher(0, client=httpx.Client(transport=httpx.MockTransport(handler)), sleep=lambda s: None)


def subject(name, share):
    return {"type": "SubjectArea", "classificationText": name, "percentageFunding": share}


def test_no_request_names_the_project_or_a_person():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"awardList": []})

    list(sources.ukri(fetcher(handler), hashed, "ecology"))
    assert {r.headers["user-agent"] for r in seen} == {"research-corpus-loader/1.0"}
    assert not any("@" in str(r.url) or "iris" in str(r.url).lower() for r in seen)


def test_a_busy_source_is_tried_again_and_a_refusal_is_not():
    replies = [429, 503, 200]
    get = fetcher(lambda r: httpx.Response(replies.pop(0), json={}))
    assert get.get("https://x.test/a").status_code == 200

    calls = []
    refused = fetcher(lambda r: calls.append(1) or httpx.Response(404))
    with pytest.raises(SourceError, match="404"):
        refused.get("https://x.test/a")
    assert len(calls) == 1


def test_a_uk_award_goes_to_the_field_with_most_of_its_funding():
    assert uk_field([subject("Astronomy - observation", 60), subject("Particle astrophysics", 40)]) == "physics_astronomy"
    assert uk_field([subject("Economics", 50), subject("Education", 50)]) == "education"
    assert uk_field([subject("Visual arts", 100)]) == ""
    assert uk_field([subject("Economics", 34), subject("History", 33), subject("Linguistics", 33)]) == ""


def uk_detail(ident, share=100):
    return {"awardListItem": {"id": ident, "projectTitle": "Rivers", "leadPersonName": {"firstName": "Ada", "surname": "Example"},
                              "grantCategory": "Research Grant"},
            "projectAdditionalData": {"abstractText": "We study <b>rivers</b>."},
            "classifications": [subject("Ecol, biodivers. & systematics", share)],
            "links": [{"entityLink": {"linkType": "Person"}, "personListItem": {"personName": {"firstName": "Bo", "surname": "Sample"}}},
                      {"entityLink": {"linkType": "Organisation"}}]}


def test_uk_awards_are_kept_only_in_their_own_field():
    def handler(request):
        if request.url.path.endswith("/awards"):
            return httpx.Response(200, json={"awardList": [{"awardListItem": {"id": i}} for i in ("a", "b")]})
        return httpx.Response(200, json=uk_detail("a") if request.url.path.endswith("/a") else uk_detail("b", 10))

    [found] = sources.ukri(fetcher(handler), hashed, "ecology")
    assert (found.key, found.text, found.country, found.licence) == ("ukri:a", "We study rivers.", "UK", "OGL v3.0")
    assert found.team == hashed(["Ada Example", "Bo Sample"])


def test_an_nsf_award_keeps_no_name_email_or_phone():
    award = {"id": "1", "title": "Rivers", "abstractText": "We study rivers.", "transType": "Standard Grant",
             "fundProgramName": "Ecosystem Science", "pdPIName": "Ada Example", "piEmail": "ada@example.test",
             "piPhone": "5550100", "pi": ["Ada Example ada@example.test"], "coPDPI": ["Bo Q Sample bo@example.test"]}
    found = next(sources.nsf(fetcher(lambda r: httpx.Response(200, json={"response": {"award": [award]}})),
                             hashed, "ecology"))
    assert found.team == hashed(["Ada Example", "Bo Sample"])
    assert not any(part in str(found).lower() for part in ("ada", "example", "5550100", "sample"))


def test_an_engineering_division_is_split_by_programme():
    awards = [{"id": str(i), "title": "t", "abstractText": "x", "fundProgramName": name}
              for i, name in enumerate(("ECI-Engineering for Civil Infr", "Dynamics, Control and System D", "GOALI"))]

    def ids(field):
        get = fetcher(lambda r: httpx.Response(200, json={"response": {"award": awards}}
                                               if r.url.params["org_code_div"] == "07030000" else {}))
        return {row.key for row in sources.nsf(get, hashed, field)}

    assert ids("civil_environmental_engineering") == {"nsf:0"}
    assert ids("electrical_mechanical_engineering") == {"nsf:1"}


ARXIV = """<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords>{}</ListRecords></OAI-PMH>"""
PAPER = """<record><metadata><arXiv xmlns="http://arxiv.org/OAI/arXiv/"><id>{id}</id><created>2023-03-01</created>
<title>Paper {id}</title><categories>{cat}</categories><license>{licence}</license>
<abstract>We show a thing.</abstract></arXiv></metadata></record>"""


def test_only_openly_licensed_arxiv_papers_of_the_field_are_kept():
    by, nc = "http://creativecommons.org/licenses/by/4.0/", "http://creativecommons.org/licenses/by-nc-sa/4.0/"
    plain = "http://arxiv.org/licenses/nonexclusive-distrib/1.0/"
    xml = ARXIV.format("".join(PAPER.format(id=i, cat=c, licence=url) for i, c, url in (
        ("1", "math.AG", by), ("2", "math.AG", plain), ("3", "math.AG", nc), ("4", "cs.LG math.AG", by))))
    found = {row.key: row.licence for row in
             sources.arxiv(fetcher(lambda r: httpx.Response(200, text=xml)), hashed, "mathematics")}
    assert found == {"arxiv:1": "CC BY"}


def test_arxiv_authors_come_back_hashed_by_paper():
    xml = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2507.06542v2</id>
    <author><name>Ada Example</name></author><author><name>Bo Sample</name></author></entry></feed>"""
    get = fetcher(lambda r: httpx.Response(200, text=xml))
    assert sources.arxiv_authors(get, hashed, ["2507.06542"]) == {"2507.06542": hashed(["Ada Example", "Bo Sample"])}


@pytest.mark.parametrize("url, name", [
    ("http://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA"),
    ("http://creativecommons.org/publicdomain/zero/1.0/", "CC0"),
    ("http://creativecommons.org/licenses/by-nc-nd/4.0/", ""), ("", ""),
])
def test_open_licences(url, name):
    assert open_licence(url) == name


def test_a_plos_paper_goes_to_the_field_most_of_its_subjects_name():
    docs = [{"id": "10.1371/a", "title_display": "Peat", "abstract": ["We dig."],
             "subject": ["/Ecology/Peat", "/Biology/Ecology/Bogs", "/Earth sciences/Soil"]},
            {"id": "10.1371/b", "title_display": "Rock", "abstract": ["We dig."],
             "subject": ["/Earth sciences/Rock", "/Earth sciences/Soil", "/Biology/Ecology"]}]
    get = fetcher(lambda r: httpx.Response(200, json={"response": {"docs": docs}}))
    assert [row.key for row in sources.plos(get, hashed, "ecology")] == ["plos:10.1371/a"]


def test_a_withdrawn_listing_is_named_when_read_again():
    with pytest.raises(SourceError, match="nsf:9 is no longer listed"):
        sources.fetch_one(fetcher(lambda r: httpx.Response(200, json={"response": {"award": []}})),
                          hashed, "nsf:9", "ecology")


def test_the_same_person_hashes_alike_and_another_salt_does_not():
    assert hashed(["Ada B. Example"]) == hashed(["ada example"]) != team_hasher(b"other")(["Ada Example"])
    assert hashed(["", " ada@example.test "]) == ()
