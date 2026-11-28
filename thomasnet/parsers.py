"""Raw ThomasNet GraphQL JSON -> clean dictionaries. Pure functions, no I/O.

Fixtures were captured from www.thomasnet.com on 2026-11-28. They include
full and sparse suppliers, missing records, empty and deep pages, every
company-type filter, capability filters, both catalog record kinds, and the
root / child / leaf category directory.
"""
from scraper_utils.dates import iso_date
from scraper_utils.text import clean, html_to_text, text_list
from scraper_utils.values import as_dict, as_list, bool_or_none, count, g, num, to_int, year
from thomasnet import refs


def _text(value):
    return clean(value)


def _html(value):
    return html_to_text(value) if isinstance(value, str) and "<" in value else clean(value)


def _bool(value):
    return bool_or_none(value)


def _link(value):
    return refs.absolute_link(_text(value))


def _address(raw):
    raw = as_dict(raw)
    return {
        "address1": _text(raw.get("address1")), "address2": _text(raw.get("address2")),
        "address3": _text(raw.get("address3")), "city": _text(raw.get("city")),
        "state": _text(raw.get("state")), "state_name": _text(raw.get("stateName")),
        "zip": _text(raw.get("zip")), "zip4": _text(raw.get("zip4")),
        "county": _text(raw.get("county")), "country": _text(raw.get("country")),
        "latitude": num(raw.get("latitude")), "longitude": num(raw.get("longitude")),
    }


def _heading(raw):
    raw = as_dict(raw)
    identifier = _text(raw.get("headingId") or raw.get("id"))
    return {
        "id": identifier, "name": _html(raw.get("name")), "natural_name": _html(raw.get("naturalName")),
        "link": refs.heading_link({"id": identifier, "urlSlug": raw.get("urlSlug")}) if identifier else None,
        "description": _html(raw.get("description")), "family_id": _text(raw.get("familyId")),
        "family_name": _text(raw.get("familyName")), "company_count": count(raw.get("companyCount")),
    }


def _person(raw):
    return {"name": _text(raw.get("name")), "title": _text(raw.get("title"))}


def _social(raw):
    return {"type": _text(raw.get("type")), "account": _text(raw.get("accountId"))}


def _certification(raw):
    return {
        "id": _text(raw.get("id")), "code": _text(raw.get("code")), "title": _text(raw.get("title")),
        "type": _text(raw.get("type")), "tier": _text(raw.get("tier")), "group": _text(raw.get("group")),
        "scope": _html(raw.get("scope")), "image": _link(raw.get("imageUrl")),
        "thumbnail": _link(raw.get("thumbnailUrl")), "document": _link(raw.get("url")),
        "date": iso_date(raw.get("date")), "is_active": _bool(raw.get("isActive")),
    }


def _product(raw, children=True):
    raw = as_dict(raw)
    result = {
        "id": _text(raw.get("id")), "item_id": _text(raw.get("itemId")), "name": _html(raw.get("name")),
        "link": _link(raw.get("url") or raw.get("thomasUrl")), "description": _html(raw.get("description")),
        "image": _link(raw.get("imageUrl")), "type": _text(raw.get("type") or raw.get("__typename")),
        "is_cad": _bool(raw.get("isCad")), "item_count": count(raw.get("itemCount")),
        "part_number": _text(raw.get("partNumber")),
    }
    if children:
        result["products"] = [_product(p, False) for p in as_list(raw.get("products"))]
    return result


def _video(raw):
    return {
        "id": _text(raw.get("id")), "title": _html(raw.get("title")), "text": _html(raw.get("text")),
        "description": _html(raw.get("description")), "duration": _text(raw.get("duration")),
        "link": _link(raw.get("url")), "image": _link(raw.get("image")), "label": _text(raw.get("label")),
        "player": _text(raw.get("player")), "type": _text(raw.get("type")),
        "uploaded_date": iso_date(raw.get("uploadedDate")),
    }


def _news(raw):
    return {
        "id": _text(raw.get("id")), "headline": _html(raw.get("headline")),
        "summary": _html(raw.get("summary")), "published_date": iso_date(raw.get("pubDate")),
        "image": _link(raw.get("image")), "type": _text(raw.get("type")),
    }


def _document(raw):
    return {
        "id": _text(raw.get("id")), "title": _html(raw.get("title")),
        "description": _html(raw.get("description") or raw.get("shortDescription")),
        "image": _link(raw.get("image") or raw.get("smallThumbnail")),
        "link": _link(raw.get("url") or raw.get("docUrl") or raw.get("pdfUrl")),
        "section": _text(raw.get("section")), "type": _text(raw.get("type")),
    }


def _capability(raw):
    return {"type": _text(raw.get("type")), "names": text_list(raw.get("names"))}


def _company_ref(raw):
    raw = as_dict(raw)
    supplier = _text(raw.get("tgramsId"))
    return {"id": supplier, "name": _text(raw.get("name")), "link": refs.supplier_link(supplier),
            "website": _link(raw.get("website")), "is_claimed": _bool(raw.get("isClaimed")),
            "is_advertiser": _bool(raw.get("isAdvertiser"))}


def parse_supplier(raw, search=False):
    """One supplier search row or full profile, retaining every public field."""
    raw = as_dict(raw)
    supplier = _text(raw.get("tgramsId"))
    result = {
        "id": supplier, "name": _text(raw.get("name")), "link": refs.supplier_link(supplier),
        "description": _html(raw.get("description")),
        "description_by_company": _html(raw.get("descriptionByCompany")),
        "type": _text(raw.get("type")), "type_label": refs.TYPE_LABELS.get(_text(raw.get("type"))),
        "other_activities": text_list(raw.get("otherActivities")),
        "tier": None if raw.get("tier") == "NONE" else _text(raw.get("tier")),
        "verification": refs.TIER_LABELS.get(_text(raw.get("tier"))),
        "website": _link(raw.get("website")), "phone": _text(raw.get("primaryPhone")),
        "address": _address(raw.get("address")),
        "annual_sales": _text(raw.get("annualSales")) if raw.get("annualSales") != "N/A" else None,
        "employee_range": _text(raw.get("numberEmployees")) if raw.get("numberEmployees") != "N/A" else None,
        "year_founded": year(raw.get("yearFounded")),
        "logo": _link(raw.get("logoUrl")), "logo_title": _text(raw.get("logoTitle")),
        "is_claimed": _bool(raw.get("isClaimed")), "is_xometry_verified": _bool(raw.get("xometryVerified")),
        "is_advertiser": _bool(raw.get("isAdvertiser")), "is_top_responder": _bool(raw.get("isTopResponder")),
        "is_multi_location": _bool(raw.get("isMultiLocation")),
        "main_location_id": _text(raw.get("mainLocationTgramsId")),
        "main_location_name": _text(raw.get("mainLocationName")),
        "location_types": [{"id": to_int(x.get("id")), "name": _text(x.get("name"))}
                           for x in as_list(raw.get("locationTypes"))],
        "heading": _heading(raw.get("heading")) if raw.get("heading") else None,
        "headings": [_heading(x) for x in as_list(raw.get("headings"))],
        "personnel": [_person(x) for x in as_list(raw.get("personnel"))],
        "social": [_social(x) for x in as_list(raw.get("social"))],
        "catalog_type": _text(raw.get("catalogType")), "video_types": text_list(raw.get("videoTypes")),
        "capabilities": [_capability(x) for x in as_list(raw.get("capabilities"))],
        "certifications": [_certification(x) for x in as_list(raw.get("certifications"))],
        "certification_totals": [{"type": _text(x.get("type")), "count": count(x.get("count"))}
                                 for x in as_list(raw.get("certificationTotals"))],
        "products": [_product(x) for x in as_list(raw.get("products"))],
        "families": [{"id": _text(x.get("id")), "name": _text(x.get("name"))} for x in as_list(raw.get("families"))],
        "videos": [_video(x) for x in as_list(raw.get("videos"))],
        "news": [_news(x) for x in as_list(raw.get("news"))],
        "additional_information": [_document(x) for x in as_list(raw.get("additionalInformation"))],
        "brands": [{"name": _text(x.get("name"))} for x in as_list(raw.get("brands"))],
        "heading_brands": [{"name": _text(x.get("name"))} for x in as_list(raw.get("headingBrands"))],
        "whitepapers": [_document(x) for x in as_list(raw.get("whitepapers"))],
        "other_headings": [_heading(x) for x in as_list(raw.get("otherHeadings"))],
        "questions_and_answers": [{"question": _html(x.get("question")), "answer": _html(x.get("answer"))}
                                  for x in as_list(raw.get("qaBlocks"))],
        "premiums": text_list(raw.get("premiums")),
        "is_affiliation_page": _bool(raw.get("isAffiliationPage")),
        "affiliated_member_of": _company_ref(raw.get("affiliatedMemberOf")) if raw.get("affiliatedMemberOf") else None,
        "affiliation_contact_link": _link(raw.get("affiliationContactUrl")),
        "affiliation_company_label": _text(raw.get("affiliationCompanyLabel")),
    }
    if search:
        result["rank"] = to_int(raw.get("rank"))
        result["distance_miles"] = num(raw.get("distance"))
        result["pdm_text"] = _html(raw.get("pdm_text"))
    if raw.get("affiliationFeaturedMembers") is not None:
        result["affiliation_featured_members"] = raw.get("affiliationFeaturedMembers")
    if raw.get("affiliationCategories") is not None:
        result["affiliation_categories"] = raw.get("affiliationCategories")
    return result


def _filter(raw):
    return {
        "id": None if raw.get("id") == "NA" else _text(raw.get("id")),
        "section": _text(raw.get("section")), "label": _html(raw.get("label")),
        "type": _text(raw.get("type") or raw.get("__typename")), "count": count(raw.get("count")),
        "group": _text(raw.get("group")), "natural_name": _html(raw.get("naturalName")),
        "slug": _text(raw.get("urlSlug")), "country": _text(raw.get("country")),
    }


def _pagination(page, limit, total):
    return {"page": page, "items_per_page": limit, "total_pages": -(-total // limit) if total else 0,
            "total_count": total}


def parse_supplier_search(data, page, limit):
    rows = [parse_supplier(x, True) for x in as_list(data.get("GetCompaniesText"))]
    total = count(data.get("GetCompaniesTextCount"))
    return {"results": rows,
            "filters": [_filter(x) for x in as_list(data.get("GetFiltersText"))] if rows or page == 1 else [],
            "pagination": _pagination(page, limit, total)}


def parse_heading_search(data, page, limit):
    heading = data.get("GetHeading")
    result = {
        "category": _heading(heading) if heading else None,
        "results": [parse_supplier(x, True) for x in as_list(data.get("GetCompanies"))],
        "filters": [_filter(x) for x in as_list(data.get("GetFilters"))]
                   if data.get("GetCompanies") or page == 1 else [],
        "pagination": _pagination(page, limit, count(data.get("GetCompaniesCount"))),
    }
    if heading:
        seo = as_dict(heading.get("seo"))
        result["category"].update({
            "meta_title": _html(seo.get("metaTitle")), "meta_description": _html(seo.get("metaDescription")),
            "seo_title": _html(seo.get("seoPageTitle")), "seo_description": _html(seo.get("seoDefinition")),
            "seo_breadcrumb": _html(seo.get("seoBreadcrumb")),
            "questions_and_answers": [{"question": _html(x.get("question")), "answer": _html(x.get("answer"))}
                                      for x in as_list(heading.get("qaBlocks"))],
        })
    return result


def parse_suggestions(data):
    return [{"id": _text(x.get("id")), "title": _html(x.get("title")), "type": _text(x.get("type")),
             "subtitle": _html(x.get("subtitle"))} for x in as_list(data.get("GetSuggestions"))]


def _category(raw):
    raw = as_dict(raw)
    slug = _text(raw.get("urlSlug"))
    return {"id": _text(raw.get("id")), "name": _html(raw.get("name")), "slug": slug,
            "link": refs.category_link(slug), "description": _html(raw.get("description")),
            "category_count": count(raw.get("categoryCount"))}


def parse_categories(data, page, limit):
    raw = data.get("GetBrowseCategory")
    if not raw:
        return None
    categories = as_list(raw.get("categories"))
    headings = as_list(raw.get("headings"))
    source = categories if categories else headings
    start = (page - 1) * limit
    selected = source[start:start + limit]
    result = {
        **_category(raw),
        "article_count": count(raw.get("articleCount")), "whitepaper_count": count(raw.get("whitepaperCount")),
        "articles": [{"title": _html(x.get("title")), "summary": _html(x.get("summary")),
                      "slug": _text(x.get("urlSlug"))} for x in as_list(raw.get("articles"))],
        "whitepapers": [_document(x) for x in as_list(raw.get("whitepapers"))],
        "categories": [_category(x) for x in selected] if categories else [],
        "headings": [_heading(x) for x in selected] if headings and not categories else [],
        "pagination": _pagination(page, limit, len(source)),
    }
    return result


def _attribute(raw):
    return {"name": _html(raw.get("name")), "values": text_list(raw.get("values"))}


def parse_product_result(raw):
    result = _product(raw, False)
    result["company"] = _company_ref(raw.get("company"))
    result["attributes"] = [_attribute(x) for x in as_list(raw.get("attributes"))]
    return result


def parse_product_search(data, page, limit):
    raw = as_dict(data.get("SearchCatalogs"))
    total = count(raw.get("totalCount"))
    return {
        "results": [parse_product_result(x) for x in as_list(raw.get("entities"))],
        "filters": [{"name": _html(x.get("name")),
                     "values": [{"name": _html(v.get("name")), "count": count(v.get("count"))}
                                for v in as_list(x.get("values"))]} for x in as_list(raw.get("filters"))],
        "pagination": _pagination(page, limit, total),
    }


def parse_supplier_products(data):
    company = as_dict(data.get("GetCompany"))
    return {"supplier": parse_supplier(company), "products": [_product(x) for x in as_list(company.get("products"))]}
