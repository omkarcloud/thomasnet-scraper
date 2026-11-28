"""GraphQL operations captured from ThomasNet's own front end on 2026-11-28."""
from pathlib import Path

_FIXTURES = Path(__file__).with_name("fixtures")
OPERATIONS = (
    "GetCompaniesTextGuided", "getCompanyBasicInfo", "getCompaniesList", "GetSuggestions",
    "GetBrowseCategories", "getSearchResultsPageInformation", "SearchCatalogs", "GetCompanyProducts",
)


def query(name):
    if name not in OPERATIONS:
        raise KeyError(name)
    return (_FIXTURES / f"{name}.graphql").read_text(encoding="utf-8")
