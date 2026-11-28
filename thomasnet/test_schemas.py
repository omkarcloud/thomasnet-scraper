"""Offline request-schema tests for /thomasnet/*."""
import os
import sys

import pytest
from marshmallow import ValidationError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thomasnet import schemas  # noqa: E402


def test_search_defaults_and_filters():
    out = schemas.SuppliersSearchSchema().load({
        "query": " cnc   machining ", "company_types": "Distributor,manufacturer",
        "validation": "Thomas_Verified", "catalog": "Products", "video_types": "Factory_Tour",
        "industries": "Aerospace", "materials": "Aluminum", "production_scales": "Prototype",
        "brands": "3M", "family_id": "159937", "sort": "Employees_DESC", "page": "2", "limit": "50",
    })
    assert out["query"] == "cnc machining" and out["company_types"] == ["D", "M"]
    assert out["validation"] == ["thomas_verified"] and out["catalog"] == "product_catalogs"
    assert out["video_types"] == ["factory_tour"] and out["sort"] == "EMPLOYEES_DESC"
    assert out["page"] == 2 and out["limit"] == 50 and out["area"] == "NA"


def test_search_rejects_unknown_choices_and_params():
    for params in ({"query": "x", "sort": "price"}, {"query": "x", "company_types": "retailer"},
                   {"query": "x", "area": "ZZ"}, {"query": "x", "limit": 201}, {"query": "x", "typo": 1}):
        with pytest.raises(ValidationError):
            schemas.SuppliersSearchSchema().load(params)


def test_radius_and_distance_need_zip():
    with pytest.raises(ValidationError) as e:
        schemas.SuppliersSearchSchema().load({"query": "x", "radius": 25})
    assert "radius" in e.value.messages
    with pytest.raises(ValidationError) as e:
        schemas.SuppliersSearchSchema().load({"query": "x", "sort": "distance"})
    assert "sort" in e.value.messages
    out = schemas.SuppliersSearchSchema().load({"query": "x", "sort": "distance", "zip": "10001", "radius": 25})
    assert out["zip"] == "10001" and out["radius"] == 25


def test_supplier_id_or_link_and_bulk_limit():
    link = "https://www.thomasnet.com/company/eagle-stainless-tube-fabrication-inc-400300/profile"
    assert schemas.SupplierDetailsSchema().load({"supplier": link}) == {"supplier": "400300"}
    assert schemas.ProductsListSchema().load({"supplier": "400300"}) == {"supplier": "400300"}
    assert schemas.SuppliersBulkSchema().load({"suppliers": f"400300,{link}"}) == {"suppliers": ["400300"]}
    with pytest.raises(ValidationError):
        schemas.SuppliersBulkSchema().load({"suppliers": ",".join(str(i) for i in range(201))})


def test_category_heading_and_browse_category_forms():
    out = schemas.CategoriesSuppliersSchema().load({
        "category": "https://www.thomasnet.com/suppliers/usa/cnc-machining-45330503"})
    assert out["category"] == "45330503" and out["query"] is None
    out = schemas.CategoriesListSchema().load({
        "category": "https://www.thomasnet.com/browse/custom-manufacturing-fabricating/additive-manufacturing-1.html"})
    assert out["category"] == "custom-manufacturing-fabricating/additive-manufacturing"
    assert schemas.CategoriesListSchema().load({})["category"] is None


def test_suggestions_limits():
    assert schemas.SuppliersSuggestionsSchema().load({"query": "cnc"})["limit"] == 8
    assert schemas.SuppliersSuggestionsSchema().load({"query": "cnc", "limit": 1000})["limit"] == 1000
    with pytest.raises(ValidationError):
        schemas.SuppliersSuggestionsSchema().load({"query": "cnc", "limit": 1001})


def test_product_attributes():
    out = schemas.ProductsSearchSchema().load({"query": "tubing", "attributes": "Material:Aluminum|Brass;Length:20 ft"})
    assert out["attributes"] == [{"name": "Material", "values": ["Aluminum", "Brass"]},
                                 {"name": "Length", "values": ["20 ft"]}]
    with pytest.raises(ValidationError):
        schemas.ProductsSearchSchema().load({"query": "tubing", "attributes": "Aluminum"})


def test_area_codes_reach_the_site_in_upper_case():
    """The site answers "Invalid area [al]": a code keeps its case whatever the caller's."""
    assert schemas.SuppliersSearchSchema().load({"query": "x", "area": "al"})["area"] == "AL"
    assert schemas.SuppliersSuggestionsSchema().load({"query": "x", "area": "Gt"})["area"] == "GT"
    assert schemas.CategoriesSuppliersSchema().load({"category": "45330503", "area": "ON"})["area"] == "ON"
    assert schemas.SuppliersSearchSchema().load({"query": "x", "area": ""})["area"] == "NA"


def test_split_states_name_their_two_areas():
    """The site answers "Invalid area [TX]" (2026-11-28): Texas is NT (North) and GT (South)."""
    for state, regions in (("TX", ("NT", "GT")), ("ny", ("DN", "UN")), ("NJ", ("JN", "JS")),
                           ("OH", ("NO", "SO")), ("PA", ("EP", "WP")), ("CA", ("CN", "CS")), ("MA", ("EM", "WM"))):
        with pytest.raises(ValidationError) as caught:
            schemas.SuppliersSearchSchema().load({"query": "x", "area": state})
        assert all(region in str(caught.value) for region in regions)
        for region in regions:
            assert schemas.SuppliersSearchSchema().load({"query": "x", "area": region})["area"] == region
    assert schemas.SuppliersSearchSchema().load({"query": "x", "area": "NW"})["area"] == "NW"
    assert schemas.SuppliersSearchSchema().load({"query": "x", "area": "nl"})["area"] == "NL"


def test_zip_plus_four_is_sent_as_five_digits():
    out = schemas.SuppliersSearchSchema().load({"query": "x", "zip": "10001-1234", "radius": 25})
    assert out["zip"] == "10001"
    with pytest.raises(ValidationError):
        schemas.SuppliersSearchSchema().load({"query": "x", "zip": "1000"})


def test_text_search_only_filters():
    """A heading's supplier list has no capability, brand or family input: the params are not offered there."""
    for param, value in (("industries", "Aerospace"), ("materials", "Aluminum"), ("production_scales", "Prototype"),
                         ("brands", "3M"), ("family_id", "159937")):
        with pytest.raises(ValidationError):
            schemas.CategoriesSuppliersSchema().load({"category": "45330503", param: value})
    out = schemas.CategoriesSuppliersSchema().load({"category": "45330503", "certifications": "ISO 9001:2015",
                                                    "company_types": "distributor", "area_type": "located"})
    assert out["certifications"] == ["ISO 9001:2015"] and out["company_types"] == ["D"] and out["area_type"] == "LOCATED"
    with pytest.raises(ValidationError):
        schemas.SuppliersSearchSchema().load({"query": "x", "family_id": "abc"})
