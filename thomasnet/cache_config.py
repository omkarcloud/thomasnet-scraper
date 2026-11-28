"""Cache TTL per /thomasnet/* endpoint, keyed on validated parameters."""
from datetime import timedelta

# Supplier profiles and catalogs change infrequently; a day bounds staleness.
SUPPLIER_CACHE = timedelta(hours=24)
# Search rankings, counts, and facet availability move more often.
SEARCH_CACHE = timedelta(hours=6)
# The taxonomy is stable; supplier counts on headings may change daily.
CATEGORY_CACHE = timedelta(hours=24)
# Suggestions are cheap to revalidate and follow current search demand.
SUGGESTION_CACHE = timedelta(hours=6)
# Catalog product attributes and supplier assignments change daily at most.
PRODUCT_CACHE = timedelta(hours=12)
