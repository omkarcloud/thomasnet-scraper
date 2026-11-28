"""ThomasNet transport: plain curl_cffi on the site's public GraphQL API.

No browser, login, cookie, or token. One chrome-impersonated session per
thread on config.THOMASNET_EXIT (direct passed every surface from the pod on
2026-11-28). Retryable failures drop the session before the next attempt.

GraphQL commonly returns errors with HTTP 200. NOT_FOUND and BAD_USER_INPUT
are final; authentication/permission failures are upstream errors because the
approved guided operation avoids them without a login.
"""
import threading

import config
import egress
from scraper_errors import BadRequest, Blocked, NotFound, UpstreamError
from scraper_utils import retry, sessions
from thomasnet.queries import query
from thomasnet.refs import SITE

IMPERSONATE = "chrome"
API_TIMEOUT = 30
GRAPHQL = SITE + "/graphql/v4/"
GRAPHQL_HEADERS = {
    "accept": "*/*",
    "content-type": "application/json",
    "origin": SITE,
    "priority": "u=1, i",
    "referer": SITE + "/suppliers/search",
    "sec-ch-device-memory": "32",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
}


class ThomasNetUpstreamError(UpstreamError):
    """Transport failure, 5xx, or an unexpected GraphQL answer — retryable."""


class ThomasNetBlocked(ThomasNetUpstreamError, Blocked):
    """403 / 429 / a challenge or non-JSON answer — retryable."""


class ThomasNetBadRequest(BadRequest):
    """The site rejected an input value — never retried."""


class ThomasNetNotFound(NotFound):
    """No such supplier, heading, or category — never retried."""


_local = threading.local()


def _session():
    return sessions.thread_session(
        _local, lambda: egress.exit_session(config.THOMASNET_EXIT, impersonate=IMPERSONATE))


def _drop_session():
    sessions.drop(_local)


def _retrying(fn):
    return retry.run(fn, config, ThomasNetUpstreamError, lambda e: _drop_session())


def _error(payload, label):
    errors = payload.get("errors") or []
    first = errors[0] if errors and isinstance(errors[0], dict) else {}
    code = (first.get("extensions") or {}).get("code")
    message = str(first.get("message") or "GraphQL request failed")[:300]
    if code == "NOT_FOUND":
        return ThomasNetNotFound(message)
    if code in ("BAD_USER_INPUT", "BAD_REQUEST"):
        return ThomasNetBadRequest(message)
    if code in ("AuthenticationError", "FORBIDDEN", "UNAUTHENTICATED"):
        return ThomasNetUpstreamError(f"{label}: {message}")
    return ThomasNetUpstreamError(f"{label}: {message}")


def graphql(operation, variables, label):
    """Send one operation exactly as the front end does and return its data."""
    body = {"operationName": operation, "variables": variables, "query": query(operation)}

    def once():
        try:
            response = _session().post(GRAPHQL, json=body, headers=GRAPHQL_HEADERS, timeout=API_TIMEOUT)
        except Exception as e:
            raise ThomasNetUpstreamError(f"request failed for {label}: {type(e).__name__}: {e}")
        if response.status_code in (401, 403, 429):
            raise ThomasNetBlocked(f"HTTP {response.status_code} for {label}")
        try:
            payload = response.json()
        except Exception:
            raise ThomasNetBlocked(f"non-JSON answer for {label}: {response.text[:120]!r}")
        if not isinstance(payload, dict):
            raise ThomasNetUpstreamError(f"unexpected answer for {label}: {response.text[:120]!r}")
        if payload.get("errors"):
            raise _error(payload, label)
        if response.status_code == 404:
            raise ThomasNetNotFound(f"{label} not found")
        if response.status_code == 400:
            raise ThomasNetBadRequest(f"{label}: {response.text[:200]}")
        if response.status_code != 200:
            raise ThomasNetUpstreamError(f"HTTP {response.status_code} for {label}")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise ThomasNetUpstreamError(f"no data for {label}: {response.text[:120]!r}")
        return data

    return _retrying(once)


def fetch_suppliers(variables):
    return graphql("GetCompaniesTextGuided", variables, "supplier search")


def fetch_supplier(supplier):
    variables = {
        "tgramsId": supplier, "withCertifications": True, "withNews": True, "withBrands": True,
        "withHeadingBrands": True, "withAdditionalInformation": True, "withWhitepapers": True,
        "withProducts": True, "withFamilies": True, "withVideos": True, "withOtherHeadings": True,
        "withCertificationTotals": True, "withAffiliatedMemberOf": True,
        "withAffiliationFeaturedMembers": True, "withAffiliationCategories": True,
    }
    return graphql("getCompanyBasicInfo", variables, f"supplier {supplier}")


def fetch_suppliers_bulk(suppliers):
    return graphql("getCompaniesList", {"input": {"tgramsIds": suppliers}}, "supplier bulk lookup")


def fetch_suggestions(text, area, limit):
    return graphql("GetSuggestions", {"type": "SUPPLIERS", "area": area, "text": text, "limit": limit},
                   "supplier suggestions")


def fetch_categories(slug, offset=0):
    return graphql("GetBrowseCategories", {"urlSlug": slug, "offset": offset}, f"category {slug or 'root'}")


def fetch_heading_suppliers(variables):
    return graphql("getSearchResultsPageInformation", variables, "heading supplier search")


def fetch_products(text, limit, offset, filters=None):
    variables = {"searchText": text, "limit": limit, "offset": offset}
    if filters:
        variables["filters"] = filters
    return graphql("SearchCatalogs", variables, "catalog product search")


def fetch_supplier_products(supplier):
    return graphql("GetCompanyProducts", {"tgramsId": supplier}, f"products of supplier {supplier}")
