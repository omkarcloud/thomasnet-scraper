"""Offline parser and resolver tests against ThomasNet's 2026-11-28 fixtures."""
import gzip
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thomasnet import parsers, refs  # noqa: E402

FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def fixture(name):
    path = os.path.join(FX, name + ".json")
    opener = gzip.open if not os.path.exists(path) and os.path.exists(path + ".gz") else open
    with opener(path + (".gz" if opener is gzip.open else ""), "rt", encoding="utf-8") as f:
        return json.load(f)


def data(name):
    return fixture(name)["data"]


def test_full_supplier_profile():
    out = parsers.parse_supplier(data("details_400300")["GetCompany"])
    assert out["id"] == "400300" and out["name"] == "Eagle Stainless Tube & Fabrication, Inc."
    assert out["link"].endswith("-400300/profile") and out["website"] == "https://eagletube.com/"
    assert out["address"]["latitude"] == 42.08720638 and out["year_founded"] == 1982
    assert len(out["personnel"]) == 3 and len(out["certifications"]) == 12
    assert out["certifications"][0]["date"] == "2024-07-22"
    assert len(out["products"]) == 10 and len(out["families"]) == 81
    assert "<p>" not in out["news"][0]["summary"]


def test_sparse_supplier_profile():
    out = parsers.parse_supplier(data("details_sparse_30710718")["GetCompany"])
    assert out["website"] is None and out["logo"] is None
    assert out["personnel"] == [] and out["products"] == [] and out["certifications"] == []
    assert len(out["headings"]) == 25 and len(out["families"]) == 13


def test_supplier_search_and_empty_page():
    out = parsers.parse_supplier_search(data("guided_page1"), 1, 25)
    assert len(out["results"]) == 25 and out["pagination"]["total_count"] == 29439
    assert out["pagination"]["total_pages"] == 1178 and len(out["filters"]) == 536
    empty = parsers.parse_supplier_search(data("guided_nonsense"), 1, 25)
    assert empty["results"] == [] and empty["pagination"]["total_pages"] == 0


def test_second_page_has_other_suppliers():
    first = parsers.parse_supplier_search(data("guided_page1"), 1, 25)["results"]
    second = parsers.parse_supplier_search(data("guided_offset_25"), 2, 25)["results"]
    assert not {x["id"] for x in first} & {x["id"] for x in second}


@pytest.mark.parametrize("name,token", [
    ("guided_type_custom_manufacturer", "C"), ("guided_type_service_company", "S"),
    ("guided_type_manufacturer", "M"), ("guided_type_finishing_service", "F"),
    ("guided_type_distributor", "D"), ("guided_type_systems_integrator", "I"),
    ("guided_type_instant_quote", "Q"), ("guided_type_manufacturers_rep", "R"),
    ("guided_type_remanufacturer", "E"), ("guided_type_network_instant_quote", "N"),
    ("guided_type_trade_association", "T"),
])
def test_every_company_type_filter(name, token):
    rows = parsers.parse_supplier_search(data(name), 1, 25)["results"]
    assert rows and all(token == row["type"] or token in row["other_activities"] for row in rows)


@pytest.mark.parametrize("name,kind,value", [
    ("guided_industry_aerospace_checked", "INDUSTRY", "Aerospace"),
    ("guided_material_aluminum_checked", "MATERIAL", "Aluminum"),
    ("guided_scale_prototype_checked", "PRODUCTION_SCALE", "Prototype"),
])
def test_capability_filters(name, kind, value):
    rows = parsers.parse_supplier_search(data(name), 1, 25)["results"]
    assert rows
    for row in rows:
        capabilities = {c["type"]: c["names"] for c in row["capabilities"]}
        assert value in capabilities.get(kind, [])


def test_validation_catalog_video_and_combined_filters():
    verified = parsers.parse_supplier_search(data("guided_validation_verified"), 1, 25)["results"]
    assert all(row["tier"] == "VERIFIED" for row in verified)
    xometry = parsers.parse_supplier_search(data("guided_validation_xometry"), 1, 25)["results"]
    assert all(row["is_xometry_verified"] for row in xometry)
    tours = parsers.parse_supplier_search(data("guided_factory_tour"), 1, 25)["results"]
    assert all("FACTORY_TOUR" in row["video_types"] for row in tours)
    combined = parsers.parse_supplier_search(data("guided_two_filters"), 1, 25)
    assert combined["pagination"]["total_count"] == 16 and len(combined["results"]) == 16


def test_sort_and_location_fixtures_parse():
    for name in ("guided_sort_employees_asc", "guided_sort_employees_desc", "guided_sort_revenue_asc",
                 "guided_sort_revenue_desc", "guided_sort_founded_asc", "guided_sort_founded_desc",
                 "guided_area_al_served", "guided_area_al_located", "guided_family_machining_equipment",
                 "guided_ownership_hispanic", "guided_catalog_services", "guided_catalog_products",
                 "guided_video_company_overview", "guided_video_product_spotlight", "guided_brand_3m"):
        assert parsers.parse_supplier_search(data(name), 1, 25)["results"]
    nearby = parsers.parse_supplier_search(data("guided_zip_distance"), 1, 25)["results"]
    assert nearby[0]["distance_miles"] < nearby[-1]["distance_miles"]


def test_heading_search_and_not_found():
    out = parsers.parse_heading_search(data("category_f_none"), 1, 25)
    assert out["category"]["id"] == "45330503" and len(out["results"]) == 25
    assert out["pagination"]["total_count"] == 485 and out["category"]["seo_title"]
    missing = parsers.parse_heading_search(data("category_f_bad_heading"), 1, 25)
    assert missing["category"] is None and missing["results"] == []


def test_suggestions():
    out = parsers.parse_suggestions(data("suggestions_cnc_machining_retry"))
    assert len(out) == 8 and {x["type"] for x in out} == {"CATEGORY", "COMPANY", "CATALOG"}
    assert out[0]["id"] == "45330503"


def test_category_directory_root_child_leaf_and_missing():
    root = parsers.parse_categories(data("categories_root"), 1, 150)
    assert len(root["categories"]) == 19 and root["pagination"]["total_count"] == 19
    child = parsers.parse_categories(data("categories_custom_manufacturing"), 1, 150)
    assert len(child["categories"]) == 63 and child["article_count"] == 107
    leaf = parsers.parse_categories(data("categories_additive_manufacturing"), 1, 150)
    assert len(leaf["headings"]) == 18 and leaf["headings"][0]["company_count"] == 1390
    assert parsers.parse_categories(data("categories_not_found"), 1, 150) is None


def test_product_search_both_record_kinds_and_pages():
    out = parsers.parse_product_search(data("products_search_stainless_tubing"), 1, 30)
    assert len(out["results"]) == 30 and out["pagination"]["total_count"] == 42
    assert {x["type"] for x in out["results"]} == {"CatalogProduct", "CatalogItem"}
    item = next(x for x in out["results"] if x["type"] == "CatalogItem")
    assert item["company"]["website"] and "part_number" in item
    assert any(x["part_number"] for x in parsers.parse_product_search(
        data("products_search_material_aluminum"), 1, 30)["results"] if x["type"] == "CatalogItem")
    second = parsers.parse_product_search(data("products_search_page_variables_offset_30"), 2, 30)
    assert len(second["results"]) == 12 and not {x["id"] for x in out["results"]} & {x["id"] for x in second["results"]}
    empty = parsers.parse_product_search(data("products_search_nonsense"), 1, 30)
    assert empty["results"] == [] and empty["pagination"]["total_count"] == 0


def test_product_attribute_filter_and_supplier_products():
    out = parsers.parse_product_search(data("products_search_material_aluminum"), 1, 30)
    assert out["pagination"]["total_count"] == 19
    assert all(any(a["name"] == "Material" and "Aluminum" in a["values"] for a in x["attributes"])
               for x in out["results"])
    products = parsers.parse_supplier_products(data("products_company_400300"))
    assert products["supplier"]["id"] == "400300" and len(products["products"]) == 10


def test_remaining_fixture_families():
    assert parsers.parse_supplier_search(data("guided_validation_registered"), 1, 25)["results"]
    assert parsers.parse_heading_search(data("category_offset_variables_offset_25"), 2, 25)["results"]
    assert parsers.parse_heading_search(data("category_f_type_distributor"), 1, 25)["results"]
    assert parsers.parse_heading_search(data("category_f_sort_employees_desc"), 1, 25)["results"]
    assert parsers.parse_heading_search(data("category_f_zip_10001_25_distance"), 1, 25)["results"]


def test_reference_resolvers():
    assert refs.resolve_supplier("400300") == "400300"
    assert refs.resolve_supplier("https://www.thomasnet.com/company/eagle-stainless-tube-fabrication-inc-400300/profile") == "400300"
    assert refs.resolve_heading("https://www.thomasnet.com/suppliers/usa/cnc-machining-45330503") == "45330503"
    assert refs.resolve_category("https://www.thomasnet.com/browse/custom-manufacturing-fabricating/additive-manufacturing-1.html") == \
        "custom-manufacturing-fabricating/additive-manufacturing"
    assert refs.resolve_suppliers("400300, 167856,400300") == ["400300", "167856"]
    with pytest.raises(ValueError):
        refs.resolve_supplier("https://example.com/company/x-400300/profile")
    with pytest.raises(ValueError):
        refs.resolve_heading("not-a-heading")
