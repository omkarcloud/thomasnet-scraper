# 🚀 ThomasNet Scraper

ThomasNet Scraper is a **free and open-source** scraper that gets you **unlimited** detailed ThomasNet data for free.

## ✨ What Can I Get?

- 🏭 **Full profiles of 500,000+ North American suppliers** — website, phone, address, revenue, headcount, year founded, certifications, key people & socials
- 🔎 **The right supplier for any part or service** — search 80,000+ categories by state, ZIP radius, company type, certification, industry & material
- 📦 **Catalog products with full specs** — product lines, specs, part numbers, images and the supplier who sells each one
- 🗂️ **The whole ThomasNet directory** — 19 top categories, 805 subcategories and the suppliers ThomasNet lists in each one

## 🏭 Example: A Full ThomasNet Supplier

```json
{
  "id": "30261323",
  "name": "Protolabs",
  "link": "https://www.thomasnet.com/company/supplier-30261323/profile",
  "description_by_company": "Protolabs is the world's leading digital manufacturer of custom prototypes and on-demand production parts…",
  "type_label": "custom manufacturer instant quote",
  "website": "https://www.protolabs.com/",
  "phone": "(877) 479-3680",
  "address": { "address1": "5540 Pioneer Creek Dr.", "city": "Maple Plain", "state": "MN", "zip": "55359", "country": "USA", "latitude": 44.9910903, "longitude": -93.6847692 },
  "annual_sales": "$250 Mil. and over",
  "employee_range": "1000+",
  "year_founded": 1999,
  "is_claimed": true,
  "personnel": [{ "name": "Nina Swienton", "title": "V.P., Marketing" }],
  "social": [{ "type": "LINKEDIN", "account": "Proto-labs" }, { "type": "TWITTER", "account": "protolabs" }],
  "certifications": [
    { "title": "ISO 9001:2015", "type": "QUALITY", "group": "ISO 9000", "date": "2026-02-27", "is_active": true }
  ],
  "certification_totals": [{ "type": "QUALITY", "count": 14 }, { "type": "REGISTRATION", "count": 8 }],
  "headings": [{ "id": "85451102", "name": "Additive Manufacturing - 3D Printing" }],
  "families": [{ "id": "163652", "name": "Additive Manufacturing Services" }, { "id": "164111", "name": "Aerospace Components" }],
  "news": [{ "headline": "Automated Ear-care Device Advances Towards Commercialization with Cool Idea! Award Grant" }]
}
```

*Trimmed for readability.*

## 🚀 Unlimited Free ThomasNet Data — Get It in 60 Seconds

1️⃣ Clone and install:
```bash
git clone https://github.com/omkarcloud/thomasnet-scraper
cd thomasnet-scraper
python -m pip install -r requirements.txt
```

2️⃣ Start the API:
```bash
python run.py
```

No browser and no proxy needed: your own connection is all it takes. If your IP ever gets blocked, set `THOMASNET_PROXY=http://user:pass@host:port` and keep going.

3️⃣ Get your first data:
```bash
curl "http://localhost:8000/suppliers/details?supplier=30261323"
```

```json
{
  "id": "30261323",
  "name": "Protolabs",
  "link": "https://www.thomasnet.com/company/supplier-30261323/profile",
  "type_label": "custom manufacturer instant quote",
  "website": "https://www.protolabs.com/",
  "phone": "(877) 479-3680",
  "address": { "address1": "5540 Pioneer Creek Dr.", "city": "Maple Plain", "state": "MN", "zip": "55359", "country": "USA" },
  "annual_sales": "$250 Mil. and over",
  "employee_range": "1000+",
  "year_founded": 1999,
  "is_claimed": true,
  "is_multi_location": true,
  "personnel": [{ "name": "Nina Swienton", "title": "V.P., Marketing" }],
  "certifications": [
    { "title": "ISO 9001:2015", "type": "QUALITY", "group": "ISO 9000", "is_active": true }
  ],
  "certification_totals": [{ "type": "QUALITY", "count": 14 }, { "type": "REGISTRATION", "count": 8 }],
  "families": [{ "id": "163652", "name": "Additive Manufacturing Services" }]
}
```

All 8 endpoints are now live at `http://localhost:8000`.

## 📚 Endpoints

8 endpoints cover everything you need.

| Endpoint | Path | Returns |
|---|---|---|
| Supplier Details | `/suppliers/details` | The whole supplier profile in a single call (website contacts: hosted API only) |
| Supplier Suggestions | `/suppliers/suggestions` | What ThomasNet suggests as you type: categories and companies |
| Search Suppliers | `/suppliers/search` | Suppliers for any part or service, 14 filters, 200 per page (website contacts: hosted API only) |
| Bulk Supplier Details | `/suppliers/bulk` | Up to 200 supplier profiles in one call: contacts, size and people (website contacts: hosted API only) |
| Supplier Products | `/products/list` | A supplier's whole product catalog with item counts |
| Search Products | `/products/search` | Catalog products with specs, part numbers and their supplier |
| Categories | `/categories/list` | The full category tree, down to every supplier heading |
| Category Suppliers | `/categories/suppliers` | The suppliers ThomasNet lists in a category, with the same filters (website contacts: hosted API only) |

## 🔍 Exploring Parameters

The same API is hosted on Omkar Cloud, and its playground is the easiest place to try parameters and see raw responses. Once a request looks right, run it locally for **unlimited free** data.

1. [Try the endpoints in the playground](https://www.omkar.cloud/tools/thomasnet-scraper/playground?utm_source=github&utm_medium=readme&utm_campaign=thomasnet-scraper&utm_content=exploring-parameters). Every parameter is pre-filled, so you see real data in one click. No sign-up needed.
2. [Sign up free](https://www.omkar.cloud/auth/sign-up?redirect=/tools/thomasnet-scraper/playground&utm_source=github&utm_medium=readme&utm_campaign=thomasnet-scraper&utm_content=exploring-parameters-sign-up) for 1,000 calls every month, no credit card.
3. Open the **Code** tab, copy the code, replace `https://thomasnet-scraper.omkar.cloud` with `http://localhost:8000` and drop the `API-Key` header. It now runs against your local API.

```python
import requests

# copied from the playground, host swapped for the local API
response = requests.get(
    "http://localhost:8000/suppliers/search",
    params={"query": "cnc machining"},
)
print(response.json())
```

## 💬 Have Questions? We Have Answers.

You're a developer — we know how hard completing a project can be. So we offer full support: just message us and we'll reply ✅ with a solution within 1 working day.

[![Message Us on WhatsApp about ThomasNet Scraper](https://raw.githubusercontent.com/omkarcloud/assets/master/images/whatsapp-us.png)](https://www.omkar.cloud/l/thomasnet-scraper-github-whatsapp)

[![Ask Us by Email about ThomasNet Scraper](https://raw.githubusercontent.com/omkarcloud/assets/master/images/ask-on-email.png)](mailto:happy.to.help@omkar.cloud?subject=Help%20with%20ThomasNet%20Scraper%20API&body=I%20need%20help%20using%20the%20ThomasNet%20Scraper%20API.)

## ⚡ Popular Scrapers by Omkar Cloud

- [**Google Maps Scraper (3,100+ GitHub Stars)**](https://github.com/omkarcloud/google-maps-scraper) — type "dentists in New York", get every business as a ready-to-call lead list: phones, emails, websites & reviews. Up to 100K free leads/month.
- [**G2 Scraper**](https://www.omkar.cloud/tools/g2-scraper) — G2 product details, ratings & AI-found contacts
- [**Website Email Contact Scraper**](https://www.omkar.cloud/tools/website-email-contact-scraper) — emails, phones & socials from any website
- [**AliExpress Scraper**](https://www.omkar.cloud/tools/aliexpress-scraper-api) — live product details, SKU variants, stock & shipping
- [**Booking Scraper**](https://www.omkar.cloud/tools/booking-scraper) — Booking.com hotels: prices, ratings, rooms & amenities
- [**Etsy Scraper**](https://www.omkar.cloud/tools/etsy-scraper) — Etsy products: prices, discounts, shops & variations

## ⭐ Love It? [Star It ⭐!](https://github.com/omkarcloud/thomasnet-scraper)

Star the repo ⭐ and become my star hero!

It's just 1 click, but it means the world to me.

[![Star us on GitHub](https://raw.githubusercontent.com/omkarcloud/google-maps-scraper/master/screenshots/star-us.png)](https://github.com/omkarcloud/thomasnet-scraper)
