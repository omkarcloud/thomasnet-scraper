"""Endpoint functions for /thomasnet/*, with validated-param caching."""
from cache import cached_call
from thomasnet import cache_config as ttl
from thomasnet import parsers, refs
from thomasnet.fetch import (ThomasNetBadRequest, ThomasNetNotFound, fetch_categories, fetch_heading_suppliers,
                             fetch_products, fetch_suggestions, fetch_supplier, fetch_supplier_products,
                             fetch_suppliers, fetch_suppliers_bulk)


def _filters(data, guided):
    filters = []
    for value in data.get("company_types") or []:
        filters.append({"typeName": "FilterOther", "id": value})
    for value in data.get("validation") or []:
        filters.append({"typeName": "FilterOther", "id": value})
    if data.get("catalog"):
        filters.append({"typeName": "FilterOther", "id": data["catalog"]})
    for value in data.get("video_types") or []:
        filters.append({"typeName": "FilterOther", "id": value})
    for value in data.get("certifications") or []:
        filters.append({"typeName": "FilterCertification", "id": value})
    if guided:
        for param, kind in (("industries", "FilterCapabilityIndustry"), ("materials", "FilterCapabilityMaterial"),
                            ("production_scales", "FilterCapabilityProductionScale"), ("brands", "FilterBrand")):
            for value in data.get(param) or []:
                filters.append({"typeName": kind, "id": value})
    return filters


def _variables(data, guided=True):
    page, limit = data["page"], data["limit"]
    variables = {
        "limit": limit, "offset": (page - 1) * limit, "area": data["area"],
        "sortType": data["sort"], "withCapabilities": True,
    }
    if guided:
        variables["searchText"] = data["query"]
        variables["areaType"] = data["area_type"]
        if data.get("family_id"):
            variables["taxonomyFamilyId"] = data["family_id"]
    else:
        variables.update({"headingId": data["category"], "fullInformation": True})
        if data.get("query"):
            variables["text"] = data["query"]
        # A heading's list has no areaType input (the variable is not declared
        # and changes nothing). Its `state`, next to the same `area`, keeps
        # the suppliers with an address there: CNC Machining in AL, 12 serving
        # it, 2 of them located in it (2026-11-28).
        if data.get("area_type") == "LOCATED" and data["area"] != "NA":
            variables["state"] = data["area"]
    for param in ("zip",):
        if data.get(param):
            variables[param] = data[param]
    if data.get("radius"):
        variables["distance"] = data["radius"]
    filters = _filters(data, guided)
    if filters:
        variables["filters"] = filters
    return variables


# The params whose values are the ids of a facet the answer lists, and the
# facet's type. A certification's id is a number and its label is not; a
# capability's or a brand's id is its label, in the site's own case.
_FACET_KINDS = {
    "certifications": "FilterCertification", "industries": "FilterCapabilityIndustry",
    "materials": "FilterCapabilityMaterial", "production_scales": "FilterCapabilityProductionScale",
    "brands": "FilterBrand",
}
_FILTER_PARAMS = ("company_types", "validation", "catalog", "video_types") + tuple(_FACET_KINDS)


def _fetch(data, guided):
    return fetch_suppliers(_variables(data, True)) if guided else fetch_heading_suppliers(_variables(data, False))


def _facets(raw, guided):
    """{param: (ids, {case-folded id or label: id})} of the facets an answer lists."""
    listed = [f for f in parsers.as_list(raw.get("GetFiltersText" if guided else "GetFilters")) if isinstance(f, dict)]
    out = {}
    for param, kind in _FACET_KINDS.items():
        rows = [f for f in listed if f.get("__typename") == kind and f.get("id") is not None]
        ids = {str(f["id"]) for f in rows}
        names = {identifier.casefold(): identifier for identifier in ids}
        for f in rows:
            if f.get("label"):
                names.setdefault(str(f["label"]).casefold(), str(f["id"]))
        out[param] = (ids, names)
    return out


def _with_site_ids(data, params, as_sent, broad):
    """`data` with every value of `params` as the site's own id. A value
    `as_sent(param, value)` vouches for stays as it is; any other is looked
    up in the facets of the search without filters (`broad`), whatever its
    case. A value those do not list is a 400."""
    out = dict(data)
    for param in params:
        values = []
        for value in data[param]:
            if as_sent(param, value):
                identifier = value
            else:
                ids, names = broad()[param]
                identifier = value if value in ids else names.get(value.casefold())
            if identifier is None:
                raise ThomasNetBadRequest(
                    f"{param}: unknown value {value!r} for this search; use the labels of the response filters"
                    + (" or their numeric ids" if param == "certifications" else ""))
            if identifier not in values:
                values.append(identifier)
        out[param] = values
    return out


def _search(data, guided):
    """(data, raw answer) of a supplier search whose facet values (the
    certifications, and on the text search the capabilities and brands) are
    the site's ids.

    The site answers a value it does not know with NO suppliers and no
    facets, and its ids are case-sensitive ("aerospace" finds nothing where
    "Aerospace" finds 5,094). An empty answer therefore says nothing about
    the values: right ones that share no supplier answer it too, and a page
    past the last has no rows either. So a value is settled against the
    facets, never by the rows: those of the answer when it lists the value
    (a page past the last still does), else those of the same search without
    filters (one more call), where its label is found in any case and the
    search is sent again with the id."""
    params = [p for p in _FACET_KINDS if data.get(p) and (guided or p == "certifications")]
    lookup = []

    def broad():
        if not lookup:
            bare = {**data, **{p: None for p in _FILTER_PARAMS}, "page": 1, "limit": 1}
            lookup.append(_facets(_fetch(bare, guided), guided))
        return lookup[0]

    if any(not value.isdigit() for value in data.get("certifications") or []):
        # a label is never an id: resolved before the search (a numeric id is sent as it is)
        data = _with_site_ids(data, ["certifications"], lambda param, value: value.isdigit(), broad)
    raw = _fetch(data, guided)
    listed = _facets(raw, guided)
    if all(value in listed[p][0] for p in params for value in data[p]):
        return data, raw
    settled = _with_site_ids(data, params, lambda param, value: value in listed[param][0], broad)
    if settled != data:
        data, raw = settled, _fetch(settled, guided)
    return data, raw


def _suppliers_search(**data):
    data, raw = _search(data, True)
    return {"query": data["query"], **parsers.parse_supplier_search(raw, data["page"], data["limit"])}


def suppliers_search(**data):
    return cached_call("thomasnet.suppliers_search", data, _suppliers_search, ttl.SEARCH_CACHE)


def _supplier_details(supplier):
    data = fetch_supplier(supplier)
    if not data.get("GetCompany"):
        raise ThomasNetNotFound(f"supplier {supplier} not found")
    return parsers.parse_supplier(data["GetCompany"])


def supplier_details(**data):
    return cached_call("thomasnet.supplier", data, _supplier_details, ttl.SUPPLIER_CACHE)


def _suppliers_bulk(suppliers):
    rows = parsers.as_list(fetch_suppliers_bulk(suppliers).get("GetCompaniesList"))
    found = {str(row.get("tgramsId")) for row in rows}
    return {
        "requested_count": len(suppliers), "found_count": len(rows),
        "not_found": [supplier for supplier in suppliers if supplier not in found],
        "results": [parsers.parse_supplier(row) for row in rows],
    }


def suppliers_bulk(**data):
    return cached_call("thomasnet.suppliers_bulk", data, _suppliers_bulk, ttl.SUPPLIER_CACHE)


def _suggestions(query, area, limit):
    results = parsers.parse_suggestions(fetch_suggestions(query, area, limit))
    return {"query": query, "area": None if area == "NA" else area, "count": len(results), "results": results}


def suppliers_suggestions(**data):
    return cached_call("thomasnet.suggestions", data, _suggestions, ttl.SUGGESTION_CACHE)


def _categories_list(category, page, limit):
    parsed = parsers.parse_categories(fetch_categories(category), page, limit)
    if parsed is None:
        raise ThomasNetNotFound(f"category {category} not found")
    return parsed


def categories_list(**data):
    return cached_call("thomasnet.categories", data, _categories_list, ttl.CATEGORY_CACHE)


def _categories_suppliers(**data):
    data, raw = _search(data, False)
    parsed = parsers.parse_heading_search(raw, data["page"], data["limit"])
    if parsed["category"] is None:
        raise ThomasNetNotFound(f"category {data['category']} not found")
    return parsed


def categories_suppliers(**data):
    return cached_call("thomasnet.category_suppliers", data, _categories_suppliers, ttl.SEARCH_CACHE)


def _attribute_facets(raw):
    """{case-folded facet name: (name, {case-folded value: value})} of a catalog answer."""
    out = {}
    for facet in parsers.as_list(parsers.as_dict(raw.get("SearchCatalogs")).get("filters")):
        if isinstance(facet, dict) and facet.get("name"):
            values = {str(v["name"]).casefold(): str(v["name"]) for v in parsers.as_list(facet.get("values"))
                      if isinstance(v, dict) and v.get("name")}
            out[str(facet["name"]).casefold()] = (str(facet["name"]), values)
    return out


def _site_attributes(query, attributes, raw):
    """`attributes` in the site's own spelling. The catalog matches facet
    names and values case-sensitively and answers NO products and no facets
    for one it does not know ("material:aluminum" finds nothing where
    "Material:Aluminum" finds the tubing), as it does for right values that
    share no product. So what the answer does not list is looked up in the
    facets of the search without attributes (one more call): a name no facet
    has is a 400; a value is corrected when the facet lists it in another
    case and kept as sent otherwise (a facet lists its 30 commonest values)."""
    listed = _attribute_facets(raw)

    def as_sent(attribute):
        name, values = listed.get(attribute["name"].casefold(), (None, {}))
        return name == attribute["name"] and all(values.get(v.casefold()) == v for v in attribute["values"])

    if all(as_sent(attribute) for attribute in attributes):
        return attributes
    broad = _attribute_facets(fetch_products(query, 1, 0))
    fixed, unknown = [], []
    for attribute in attributes:
        facet = broad.get(attribute["name"].casefold()) or listed.get(attribute["name"].casefold())
        if facet is None:
            unknown.append(attribute["name"])
            continue
        name, values = facet
        fixed.append({"name": name, "values": [values.get(v.casefold(), v) for v in attribute["values"]]})
    if unknown:
        raise ThomasNetBadRequest(f"attributes: no facet named {', '.join(unknown)} for this search")
    return fixed


def _products_search(query, page, limit, attributes):
    offset = (page - 1) * limit
    raw = fetch_products(query, limit, offset, attributes)
    if attributes:
        fixed = _site_attributes(query, attributes, raw)
        if fixed != attributes:
            raw = fetch_products(query, limit, offset, fixed)
    return {"query": query, **parsers.parse_product_search(raw, page, limit)}


def products_search(**data):
    return cached_call("thomasnet.products_search", data, _products_search, ttl.PRODUCT_CACHE)


def _products_list(supplier):
    data = fetch_supplier_products(supplier)
    if not data.get("GetCompany"):
        raise ThomasNetNotFound(f"supplier {supplier} not found")
    return parsers.parse_supplier_products(data)


def products_list(**data):
    return cached_call("thomasnet.supplier_products", data, _products_list, ttl.PRODUCT_CACHE)
