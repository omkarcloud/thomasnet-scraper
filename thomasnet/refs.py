"""ThomasNet reference resolvers, link builders, and public choice tables.

A supplier reference is its numeric tgramsId or /company/<slug>-<id>/profile
link. A heading reference is its numeric id or /suppliers/<area>/<slug>-<id>
link. A category reference is its browse slug or /browse/<slug>-1.html link.
"""
import re
from urllib.parse import unquote, urlparse

SITE = "https://www.thomasnet.com"
MAX_BULK_SUPPLIERS = 200       # 200 ids answered successfully on 2026-11-28
MAX_PAGE = 10000

SUPPLIER_HELP = "Must be a numeric ThomasNet supplier id or a thomasnet.com supplier profile link."
HEADING_HELP = "Must be a numeric ThomasNet heading id or a thomasnet.com supplier category link."
CATEGORY_HELP = "Must be a ThomasNet browse category slug or category link."

SORTS = {
    "recommended": "RECOMMENDED",
    "employees_asc": "EMPLOYEES_ASC",
    "employees_desc": "EMPLOYEES_DESC",
    "revenue_asc": "REVENUE_ASC",
    "revenue_desc": "REVENUE_DESC",
    "founded_asc": "FOUNDED_ASC",
    "founded_desc": "FOUNDED_DESC",
    "distance": "DISTANCE",
}
AREA_TYPES = {"served": "SERVED", "located": "LOCATED"}
COMPANY_TYPES = {
    "custom_manufacturer": "C", "service_company": "S", "manufacturer": "M",
    "finishing_service_company": "F", "distributor": "D", "turnkey_systems_integrator": "I",
    "custom_manufacturer_instant_quote": "Q", "manufacturers_rep": "R", "remanufacturer": "E",
    "custom_manufacturer_network_instant_quote": "N", "trade_association": "T",
}
VALIDATIONS = {"thomas_verified": "thomas_verified", "xometry_partner": "xometry_verified",
               "thomas_registered": "thomas_registered"}
CATALOGS = {"services": "capabilities_profile", "products": "product_catalogs"}
VIDEO_TYPES = {"factory_tour": "factory_tour", "company_overview": "company_overview",
               "product_spotlight": "product_spotlight"}
TYPE_LABELS = {token: name.replace("_", " ") for name, token in COMPANY_TYPES.items()}
TIER_LABELS = {"VERIFIED": "Thomas Verified", "REGISTERED": "Thomas Registered", "NONE": None}


def _path(value, help_text):
    if value.startswith("/") and not value.startswith("//"):
        return unquote(value.split("?", 1)[0].split("#", 1)[0])
    if not value.startswith(("http://", "https://", "//", "www.thomasnet.com/", "thomasnet.com/")):
        return None
    url = ("https:" + value) if value.startswith("//") else value
    if not url.startswith("http"):
        url = "https://" + url
    host = (urlparse(url).hostname or "").lower()
    if host != "thomasnet.com" and not host.endswith(".thomasnet.com"):
        raise ValueError("Must be a thomasnet.com link.")
    return unquote(urlparse(url).path or "/")


def resolve_supplier(value):
    value = (value or "").strip()
    path = _path(value, SUPPLIER_HELP)
    if path is not None:
        match = re.search(r"/company/[a-z0-9-]*-([0-9]+)/profile/?$", path, re.I)
        if match:
            return match.group(1)
        raise ValueError(SUPPLIER_HELP)
    if value.isdigit():
        return value
    raise ValueError(SUPPLIER_HELP)


def resolve_suppliers(value):
    ids = []
    for raw in str(value or "").split(","):
        if raw.strip():
            supplier = resolve_supplier(raw.strip())
            if supplier not in ids:
                ids.append(supplier)
    if not ids:
        raise ValueError(SUPPLIER_HELP)
    if len(ids) > MAX_BULK_SUPPLIERS:
        raise ValueError(f"At most {MAX_BULK_SUPPLIERS} suppliers per call.")
    return ids


def resolve_heading(value):
    value = (value or "").strip()
    path = _path(value, HEADING_HELP)
    if path is not None:
        match = re.search(r"/suppliers/(?:[a-z-]+/)?[a-z0-9-]*-([0-9]+)/?$", path, re.I)
        if match:
            return match.group(1)
        raise ValueError(HEADING_HELP)
    if value.isdigit():
        return value
    raise ValueError(HEADING_HELP)


def resolve_category(value):
    value = (value or "").strip().strip("/")
    path = _path(value, CATEGORY_HELP)
    if path is not None:
        match = re.search(r"/browse/(.+?)(?:-1)?\.html/?$", path, re.I)
        if match:
            return match.group(1).strip("/")
        raise ValueError(CATEGORY_HELP)
    if re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)*$", value, re.I):
        return value
    raise ValueError(CATEGORY_HELP)


def supplier_link(supplier):
    return f"{SITE}/company/supplier-{supplier}/profile" if supplier else None


def heading_link(heading, area="usa"):
    slug = heading.get("urlSlug") if isinstance(heading, dict) else None
    identifier = heading.get("id") if isinstance(heading, dict) else heading
    return f"{SITE}/suppliers/{area}/{slug or 'heading'}-{identifier}" if identifier else None


def category_link(slug):
    return f"{SITE}/browse/{slug}-1.html" if slug else f"{SITE}/browse"


def absolute_link(value):
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    if value.startswith("//"):
        return "https:" + value
    if value.startswith(("http://", "https://")):
        return value
    return SITE + "/" + value.lstrip("/")
