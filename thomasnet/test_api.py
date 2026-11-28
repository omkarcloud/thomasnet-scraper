"""Offline transport and endpoint tests; network and cache are replaced."""
import gzip
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from thomasnet import api, fetch  # noqa: E402
from scraper_errors import BadRequest, Blocked, NotFound, UpstreamError  # noqa: E402

FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def fixture(name):
    path = os.path.join(FX, name + ".json")
    opener = gzip.open if not os.path.exists(path) and os.path.exists(path + ".gz") else open
    with opener(path + (".gz" if opener is gzip.open else ""), "rt", encoding="utf-8") as f:
        return json.load(f)


class Answer:
    def __init__(self, status=200, body=None):
        self.status_code = status
        self.text = body if isinstance(body, str) else json.dumps(body if body is not None else {"data": {}})
        self.headers = {"content-type": "application/json"}

    def json(self):
        return json.loads(self.text)


class Wire:
    def __init__(self, monkeypatch, *answers):
        self.answers = list(answers)
        self.sent = []
        self.dropped = 0
        monkeypatch.setattr(fetch, "_session", lambda: self)
        monkeypatch.setattr(fetch, "_drop_session", self.drop)
        monkeypatch.setattr(fetch.retry.time, "sleep", lambda seconds: None)

    def drop(self):
        self.dropped += 1

    def post(self, url, json, headers, timeout):
        self.sent.append({"url": url, "body": json, "headers": headers, "timeout": timeout})
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


def test_every_captured_operation_loads():
    from thomasnet.queries import OPERATIONS, query
    assert set(OPERATIONS) == {"GetCompaniesTextGuided", "getCompanyBasicInfo", "getCompaniesList", "GetSuggestions",
                               "GetBrowseCategories", "getSearchResultsPageInformation", "SearchCatalogs",
                               "GetCompanyProducts"}
    assert all(query(name).lstrip().startswith("query ") for name in OPERATIONS)


def test_error_taxonomy():
    assert issubclass(fetch.ThomasNetBlocked, Blocked)
    assert issubclass(fetch.ThomasNetUpstreamError, UpstreamError)
    assert issubclass(fetch.ThomasNetBadRequest, BadRequest)
    assert issubclass(fetch.ThomasNetNotFound, NotFound)


def test_graphql_sends_captured_operation_and_headers(monkeypatch):
    wire = Wire(monkeypatch, Answer(body=fixture("suggestions_cnc_machining_retry")))
    out = fetch.fetch_suggestions("cnc machining", "NA", 8)
    assert len(out["GetSuggestions"]) == 8
    sent = wire.sent[0]
    assert sent["body"]["operationName"] == "GetSuggestions"
    assert sent["body"]["variables"] == {"type": "SUPPLIERS", "area": "NA", "text": "cnc machining", "limit": 8}
    assert sent["body"]["query"].startswith("query GetSuggestions")
    assert sent["headers"]["content-type"] == "application/json"
    assert "accept-language" not in sent["headers"] and "user-agent" not in sent["headers"]


def test_not_found_is_not_retried(monkeypatch):
    wire = Wire(monkeypatch, Answer(404, fixture("details_not_found")))
    with pytest.raises(fetch.ThomasNetNotFound):
        fetch.fetch_supplier("999999999")
    assert len(wire.sent) == 1 and wire.dropped == 0


def test_bad_area_is_not_retried(monkeypatch):
    wire = Wire(monkeypatch, Answer(body=fixture("guided_bad_area")))
    with pytest.raises(fetch.ThomasNetBadRequest):
        fetch.fetch_suppliers({"searchText": "cnc machining", "area": "ZZ"})
    assert len(wire.sent) == 1


def test_blocked_then_success_drops_session(monkeypatch):
    monkeypatch.setattr(config, "MAX_RETRIES", 2)
    wire = Wire(monkeypatch, Answer(403, "Just a moment"), Answer(body=fixture("suggestions_cnc_machining_retry")))
    assert len(fetch.fetch_suggestions("cnc machining", "NA", 8)["GetSuggestions"]) == 8
    assert len(wire.sent) == 2 and wire.dropped == 1


def test_search_builds_guided_variables(monkeypatch):
    seen = []
    monkeypatch.setattr(api, "fetch_suppliers", lambda variables: seen.append(variables) or fixture("guided_two_filters")["data"])
    out = api._suppliers_search(query="cnc machining", page=1, limit=25, area="NA", area_type="SERVED",
                                zip=None, radius=None, sort="RECOMMENDED", company_types=["D"],
                                certifications=["176"], validation=None, catalog=None, video_types=None,
                                industries=None, materials=None, production_scales=None, brands=None, family_id=None)
    assert out["pagination"]["total_count"] == 16
    assert seen[0]["filters"] == [{"typeName": "FilterOther", "id": "D"},
                                  {"typeName": "FilterCertification", "id": "176"}]


def test_unknown_capability_value_is_400(monkeypatch):
    monkeypatch.setattr(api, "fetch_suppliers", lambda variables: fixture("guided_page1")["data"])
    with pytest.raises(fetch.ThomasNetBadRequest):
        api._suppliers_search(query="cnc machining", page=1, limit=25, area="NA", area_type="SERVED",
                              zip=None, radius=None, sort="RECOMMENDED", company_types=None,
                              certifications=None, validation=None, catalog=None, video_types=None,
                              industries=["Not An Industry"], materials=None, production_scales=None,
                              brands=None, family_id=None)


def test_certification_label_is_resolved(monkeypatch):
    calls = []
    def answer(variables):
        calls.append(variables)
        return fixture("guided_page1" if len(calls) == 1 else "guided_perm_cert_176")["data"] \
            if os.path.exists(os.path.join(FX, "guided_perm_cert_176.json")) else fixture("guided_page1")["data"]
    monkeypatch.setattr(api, "fetch_suppliers", answer)
    api._suppliers_search(query="cnc machining", page=1, limit=25, area="NA", area_type="SERVED",
                          zip=None, radius=None, sort="RECOMMENDED", company_types=None,
                          certifications=["ISO 9001:2015"], validation=None, catalog=None, video_types=None,
                          industries=None, materials=None, production_scales=None, brands=None, family_id=None)
    assert len(calls) == 2 and calls[1]["filters"] == [{"typeName": "FilterCertification", "id": "157"}]


def test_missing_supplier_and_category(monkeypatch):
    monkeypatch.setattr(api, "fetch_supplier", lambda supplier: {"GetCompany": None})
    with pytest.raises(fetch.ThomasNetNotFound):
        api._supplier_details("999999999")
    monkeypatch.setattr(api, "fetch_categories", lambda slug: {"GetBrowseCategory": None})
    with pytest.raises(fetch.ThomasNetNotFound):
        api._categories_list("missing", 1, 150)


def test_bulk_reports_missing_ids(monkeypatch):
    monkeypatch.setattr(api, "fetch_suppliers_bulk", lambda suppliers: fixture("bulk_3_retry")["data"])
    out = api._suppliers_bulk(["400300", "167856", "449994", "999999999"])
    assert out["requested_count"] == 4 and out["found_count"] == 3 and out["not_found"] == ["999999999"]


# ---- facet values: settled against the facets, never by the rows ----------------------------

SEARCH = dict(query="cnc machining", page=1, limit=25, area="NA", area_type="SERVED", zip=None, radius=None,
              sort="RECOMMENDED", company_types=None, certifications=None, validation=None, catalog=None,
              video_types=None, industries=None, materials=None, production_scales=None, brands=None, family_id=None)
HEADING = dict(category="45330503", query=None, page=1, limit=25, area="NA", area_type="SERVED", zip=None,
               radius=None, sort="RECOMMENDED", company_types=None, certifications=None, validation=None,
               catalog=None, video_types=None)


def _site(monkeypatch, answer):
    """api.fetch_suppliers answered by answer(ids of the filters sent) -> fixture name; the calls made."""
    calls = []

    def fetch_suppliers(variables):
        calls.append(variables)
        return fixture(answer([f["id"] for f in variables.get("filters") or []]))["data"]
    monkeypatch.setattr(api, "fetch_suppliers", fetch_suppliers)
    return calls


def test_a_capability_in_another_case_is_sent_again_with_the_sites_id(monkeypatch):
    """The site's ids are case-sensitive: "aerospace" answers no suppliers and no facets."""
    calls = _site(monkeypatch, lambda ids: {(): "guided_page1", ("aerospace",): "guided_nonsense",
                                            ("Aerospace",): "guided_industry_aerospace_checked"}[tuple(ids)])
    out = api._suppliers_search(**{**SEARCH, "industries": ["aerospace"]})
    assert out["pagination"]["total_count"] == 5094 and len(out["results"]) == 25
    assert [[f["id"] for f in c.get("filters") or []] for c in calls] == [["aerospace"], [], ["Aerospace"]]
    assert calls[1]["limit"] == 1 and calls[1]["offset"] == 0          # the facets of the search without filters


def test_right_values_that_share_no_supplier_are_an_empty_page_not_a_400(monkeypatch):
    calls = _site(monkeypatch, lambda ids: "guided_nonsense" if ids else "guided_page1")
    out = api._suppliers_search(**{**SEARCH, "industries": ["Aerospace"], "certifications": ["157"],
                                   "company_types": ["T"]})
    assert out["results"] == [] and out["pagination"]["total_count"] == 0
    assert len(calls) == 2 and "filters" not in calls[1]               # the search, then the facets: nothing to correct


def test_a_page_past_the_last_keeps_its_filter(monkeypatch):
    """No rows, but the answer still lists the brand: one call, an empty page."""
    past = fixture("guided_brand_3m")["data"]
    past = {**past, "GetCompaniesText": []}
    seen = []
    monkeypatch.setattr(api, "fetch_suppliers", lambda variables: seen.append(variables) or past)
    out = api._suppliers_search(**{**SEARCH, "brands": ["3M"], "page": 2})
    assert out["results"] == [] and out["pagination"]["total_count"] == 5 and len(seen) == 1


def test_a_value_no_facet_lists_is_400_and_names_it(monkeypatch):
    _site(monkeypatch, lambda ids: "guided_nonsense" if ids else "guided_page1")
    with pytest.raises(fetch.ThomasNetBadRequest, match="materials: unknown value 'Unobtainium'"):
        api._suppliers_search(**{**SEARCH, "industries": ["Aerospace"], "materials": ["Unobtainium"]})


def test_a_numeric_certification_next_to_a_label_is_sent_as_it_is(monkeypatch):
    calls = _site(monkeypatch, lambda ids: "guided_page1")
    api._suppliers_search(**{**SEARCH, "certifications": ["iso 9001:2015", "157", "176"]})
    assert [f["id"] for f in calls[-1]["filters"]] == ["157", "176"] and len(calls) == 2


def test_heading_search_variables(monkeypatch):
    """A heading's list has no areaType: `located` is its `state` next to the area."""
    seen = []
    monkeypatch.setattr(api, "fetch_heading_suppliers",
                        lambda variables: seen.append(variables) or fixture("category_f_none")["data"])
    api._categories_suppliers(**HEADING)
    api._categories_suppliers(**{**HEADING, "area": "AL", "area_type": "LOCATED"})
    api._categories_suppliers(**{**HEADING, "area_type": "LOCATED"})
    assert all("areaType" not in v and v["headingId"] == "45330503" for v in seen)
    assert "state" not in seen[0] and seen[1]["area"] == seen[1]["state"] == "AL" and "state" not in seen[2]


def test_heading_certification_that_meets_no_supplier_is_an_empty_page(monkeypatch):
    empty = {**fixture("category_f_none")["data"], "GetCompanies": [], "GetCompaniesCount": 0, "GetFilters": []}
    seen = []
    monkeypatch.setattr(api, "fetch_heading_suppliers", lambda variables: seen.append(variables) or (
        empty if variables.get("filters") else fixture("category_f_none")["data"]))
    out = api._categories_suppliers(**{**HEADING, "certifications": ["146"], "company_types": ["T"]})
    assert out["results"] == [] and out["category"]["id"] == "45330503" and len(seen) == 2


def _catalog(monkeypatch, answer):
    calls = []

    def fetch_products(text, limit, offset, filters=None):
        calls.append({"limit": limit, "offset": offset, "filters": filters})
        return fixture(answer(filters))["data"]
    monkeypatch.setattr(api, "fetch_products", fetch_products)
    return calls


def test_product_attributes_are_sent_in_the_sites_spelling(monkeypatch):
    """The catalog matches names and values case-sensitively and answers nothing for another case."""
    right = [{"name": "Material", "values": ["Aluminum"]}]
    calls = _catalog(monkeypatch, lambda filters: "products_search_stainless_tubing" if not filters else
                     "products_search_material_aluminum" if filters == right else "products_search_nonsense")
    out = api._products_search("stainless tubing", 2, 30, [{"name": "material", "values": ["aluminum"]}])
    assert out["pagination"]["total_count"] == 19
    assert [c["filters"] for c in calls] == [[{"name": "material", "values": ["aluminum"]}], None, right]
    assert (calls[0]["offset"], calls[1]["limit"], calls[2]["offset"]) == (30, 1, 30)


def test_product_attributes_right_but_without_products_and_unknown_facets(monkeypatch):
    calls = _catalog(monkeypatch, lambda filters: "products_search_nonsense" if filters else "products_search_stainless_tubing")
    out = api._products_search("stainless tubing", 1, 30, [{"name": "Material", "values": ["Aluminum"]},
                                                           {"name": "Length", "values": ["999 ft"]}])
    assert out["results"] == [] and len(calls) == 2                    # an empty page, nothing to correct
    with pytest.raises(fetch.ThomasNetBadRequest, match="no facet named Bogus"):
        api._products_search("stainless tubing", 1, 30, [{"name": "Bogus", "values": ["Thing"]}])
