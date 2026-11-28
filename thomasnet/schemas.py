"""Marshmallow request schemas for /thomasnet/*.

Supplier, heading, and category inputs each accept an id/slug or site link.
List filters use public names; refs.py maps them to ThomasNet's tokens.
"""
import re

from marshmallow import ValidationError, fields, validates_schema

from schema_fields import (BaseSchema, ChoiceField, CommaListField, LimitField, PageField, PositiveInt,
                           QueryField, RefField, StrippedString)
from thomasnet import refs

MAX_LIMIT = 200
MAX_SUGGESTIONS = 1000
# Each code maps to itself: the site takes the upper-case code only ("al" is
# answered "Invalid area [al]", 2026-11-28), and a ChoiceField given a plain
# list returns the lower-cased value. The codes are the site's own areas
# (GetGeoTermSuggestions `area`, 2026-11-28): seven states are split in two
# and their postal code is no area ("Invalid area [TX]"), and NT is Texas
# North, so the Northwest Territories are NW (Newfoundland and Labrador is NL).
SPLIT_STATES = {
    "CA": "CN (California North) or CS (California South)",
    "MA": "EM (Massachusetts East) or WM (Massachusetts West)",
    "NJ": "JN (New Jersey North) or JS (New Jersey South)",
    "NY": "DN (New York Metro) or UN (New York Upstate)",
    "OH": "NO (Ohio North) or SO (Ohio South)",
    "PA": "EP (Pennsylvania East) or WP (Pennsylvania West)",
    "TX": "NT (Texas North) or GT (Texas South)",
}
AREAS = {code: code for code in (
    "NA AL AK AZ AR CN CS CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD EM WM MI MN MS MO MT NE NV NH "
    "JN JS NM DN UN NC ND NO SO OK OR EP WP PR RI SC SD TN NT GT UT VT VA WA WV WI WY "
    "AB BC MB NB NL NS NW NU ON PE QC SK YT").split()}


class SupplierField(RefField):
    resolver = staticmethod(refs.resolve_supplier)


class SuppliersField(RefField):
    resolver = staticmethod(refs.resolve_suppliers)


class HeadingField(RefField):
    resolver = staticmethod(refs.resolve_heading)


class CategoryField(RefField):
    resolver = staticmethod(refs.resolve_category)


class DefaultedChoice(ChoiceField):
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs)
        return self.load_default if value is None and isinstance(self.load_default, str) else value


class AreaField(DefaultedChoice):
    """An area code; a split state's postal code is answered with its two areas."""
    def _deserialize(self, value, attr, data, **kwargs):
        code = value.strip().upper() if isinstance(value, str) else None
        if code in SPLIT_STATES:
            raise ValidationError(f"The site splits {code} in two: use {SPLIT_STATES[code]}.")
        return super()._deserialize(value, attr, data, **kwargs)


class ZipField(StrippedString):
    """A US ZIP code -> its five digits. The site matches the 5-digit code
    only: "10001-1234" answered no suppliers where "10001" answered 504
    (2026-11-28), so the +4 part is accepted and dropped."""
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs)
        if value is not None and not re.match(r"^\d{5}(?:-\d{4})?$", value):
            raise ValidationError("Must be a US ZIP code (10001 or 10001-1234).")
        return value[:5] if value is not None else None


class FamilyIdField(StrippedString):
    """A taxonomy family id (the id of a Narrow By Category filter). The
    site answers another search, not an error, for a value that is no id
    ("abc": 17,348 suppliers where the search itself has 29,439)."""
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs)
        if value is not None and not re.match(r"^[0-9]{1,20}$", value):
            raise ValidationError("Must be a numeric family id from the Narrow By Category filters.")
        return value


class AttributesField(fields.Field):
    """'Material:Aluminum;Form / Shape:Round' -> GraphQL catalog filters."""
    def _deserialize(self, value, attr, data, **kwargs):
        filters = []
        for item in str(value or "").split(";"):
            name, separator, raw_values = item.partition(":")
            values = [v.strip() for v in raw_values.split("|") if v.strip()]
            if item.strip() and (not separator or not name.strip() or not values):
                raise ValidationError("Each attribute must be Name:Value, with multiple values separated by |.")
            if name.strip():
                filters.append({"name": name.strip(), "values": values})
        return filters or None


def _page():
    return PageField(max_page=refs.MAX_PAGE, metadata={"description": "page number, from 1"})


def _limit():
    return LimitField(default=25, max_size=MAX_LIMIT, metadata={"description": "rows per page, up to 200"})


def _area():
    return AreaField(AREAS, load_default="NA", metadata={
        "description": "North American area code: NA (default), a state/province code, or a regional code "
                       "for the states the site splits in two (CN/CS, EM/WM, JN/JS, DN/UN, NO/SO, EP/WP, NT/GT)"})


def _sort():
    return DefaultedChoice(refs.SORTS, load_default="RECOMMENDED", metadata={
        "description": "recommended (default), employees_asc/desc, revenue_asc/desc, founded_asc/desc, or distance"})


class _SupplierFilters(BaseSchema):
    page = _page()
    limit = _limit()
    area = _area()
    area_type = DefaultedChoice(refs.AREA_TYPES, load_default="SERVED", metadata={
        "description": "served (default) finds suppliers serving the area; located requires a presence there"})
    zip = ZipField(load_default=None, metadata={"description": "US ZIP code for a radius search"})
    radius = PositiveInt(max_value=250, metadata={"description": "radius in miles around zip, up to 250"})
    sort = _sort()
    company_types = CommaListField(value_map=refs.COMPANY_TYPES, max_items=11, metadata={
        "description": "comma-separated company types; matches primary and secondary activities"})
    certifications = CommaListField(upper=False, max_items=25, metadata={
        "description": "comma-separated certification names or numeric ids shown in the response filters"})
    validation = CommaListField(value_map=refs.VALIDATIONS, max_items=3, metadata={
        "description": "thomas_verified, xometry_partner, and/or thomas_registered"})
    catalog = ChoiceField(refs.CATALOGS, metadata={"description": "services or products catalog profiles only"})
    video_types = CommaListField(value_map=refs.VIDEO_TYPES, max_items=3, metadata={
        "description": "factory_tour, company_overview, and/or product_spotlight"})

    @validates_schema
    def _location_dependencies(self, data, **kwargs):
        if data.get("radius") and not data.get("zip"):
            raise ValidationError("radius needs zip.", "radius")
        if data.get("sort") == "DISTANCE" and not data.get("zip"):
            raise ValidationError("sort=distance needs zip.", "sort")


class SuppliersSearchSchema(_SupplierFilters):
    # The capability, brand and family filters belong to the text search only:
    # a heading's supplier list answers no such facets and has no family input,
    # so /categories/suppliers does not offer them (they would be ignored).
    query = QueryField(metadata={"description": "product, service, category, or supplier search text"})
    industries = CommaListField(upper=False, max_items=20, metadata={
        "description": "comma-separated industry names shown in capability filters, e.g. Aerospace"})
    materials = CommaListField(upper=False, max_items=20, metadata={
        "description": "comma-separated material names shown in capability filters, e.g. Aluminum"})
    production_scales = CommaListField(upper=False, max_items=10, metadata={
        "description": "comma-separated production scales, e.g. Prototype or Production Runs"})
    brands = CommaListField(upper=False, max_items=20, metadata={
        "description": "comma-separated brand names shown in brand filters"})
    family_id = FamilyIdField(load_default=None, metadata={
        "description": "numeric taxonomy family id shown in Narrow By Category filters"})


class CategoriesSuppliersSchema(_SupplierFilters):
    category = HeadingField(metadata={"description": "numeric supplier heading id or ThomasNet category link"})
    query = QueryField(required=False, load_default=None, metadata={
        "description": "optional text to narrow suppliers within the heading"})


class SupplierDetailsSchema(BaseSchema):
    supplier = SupplierField(metadata={"description": "numeric supplier id or ThomasNet profile link"})


class SuppliersBulkSchema(BaseSchema):
    suppliers = SuppliersField(metadata={
        "description": "up to 200 supplier ids or profile links, comma-separated"})


class SuppliersSuggestionsSchema(BaseSchema):
    query = QueryField(max_length=100, metadata={"description": "partial supplier, category, or catalog search text"})
    area = _area()
    limit = LimitField(default=8, max_size=MAX_SUGGESTIONS, metadata={
        "description": "suggestions to return, up to 1000"})


class CategoriesListSchema(BaseSchema):
    category = CategoryField(required=False, load_default=None, metadata={
        "description": "browse category slug or link; omit for the 19 root categories"})
    page = _page()
    limit = LimitField(default=150, max_size=150, metadata={"description": "categories/headings per page, up to 150"})


class ProductsSearchSchema(BaseSchema):
    query = QueryField(metadata={"description": "catalog product search text"})
    page = _page()
    limit = _limit()
    attributes = AttributesField(load_default=None, metadata={
        "description": "attribute filters as Name:Value; separate filters with ; and values with |"})


class ProductsListSchema(BaseSchema):
    supplier = SupplierField(metadata={"description": "numeric supplier id or ThomasNet profile link"})
