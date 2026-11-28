"""Use the scraper straight from Python, no server needed.

    python main.py

Each call validates its params with the same schema the API uses (so the
defaults apply) and returns the same JSON the API does, except that a list
keeps its `pagination` block instead of next / previous links. The results
are written to output/*.json.
"""
import json
import os

from thomasnet import api, schemas
from schema_fields import load_query

os.makedirs("output", exist_ok=True)


def run(schema_cls, impl, **params):
    data, error = load_query(schema_cls, {k: str(v) for k, v in params.items()})
    if error:
        raise ValueError(error)
    return impl(**data)


def save(name, data):
    path = os.path.join("output", name)
    with open(path, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"saved {path}")


if __name__ == "__main__":
    # Protolabs' full profile: website, phone, address, revenue, headcount, certifications, key people, news
    save("suppliers_details.json", run(schemas.SupplierDetailsSchema, api.supplier_details, supplier='30261323'))

    # what ThomasNet suggests as you type: categories with their supplier counts, and companies
    save("suppliers_suggestions.json", run(schemas.SuppliersSuggestionsSchema, api.suppliers_suggestions, query='cnc machining'))

    # CNC machining suppliers across North America, 25 per page, with the filters you can narrow by
    save("suppliers_search.json", run(schemas.SuppliersSearchSchema, api.suppliers_search, query='cnc machining'))
