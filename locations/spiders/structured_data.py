"""Generic spider for store / branch locator pages that publish schema.org JSON-LD.

Many store-locator pages embed their locations as JSON-LD (`<script type="application/ld+json">`)
with types such as Store, LocalBusiness, GasStation or Restaurant. This spider reads those
blocks and turns each location into a GeojsonPointItem.

Usage:
    scrapy crawl structured_data -a urls="https://example.com/stores" -O stores.geojson

Only crawl sites whose robots.txt and terms allow it (ROBOTSTXT_OBEY is on).
"""
import hashlib
import json

import scrapy

from locations.items import GeojsonPointItem

PLACE_TYPES = {
    "Place", "LocalBusiness", "Store", "GasStation", "AutoRepair", "Restaurant", "CafeOrCoffeeShop",
    "BankOrCreditUnion", "Pharmacy", "Hotel", "GroceryStore", "ClothingStore", "ElectronicsStore",
    "AutomotiveBusiness", "FoodEstablishment", "MedicalBusiness", "FinancialService",
}


def _types(node):
    t = node.get("@type", [])
    return set(t if isinstance(t, list) else [t])


def _walk(data):
    """Yield every dict inside a JSON-LD document (handles @graph and nested lists)."""
    if isinstance(data, dict):
        yield data
        for value in data.values():
            yield from _walk(value)
    elif isinstance(data, list):
        for value in data:
            yield from _walk(value)


def _text(value):
    if isinstance(value, dict):
        return value.get("name") or value.get("@id")
    if isinstance(value, list):
        return ", ".join(filter(None, (_text(v) for v in value))) or None
    return str(value).strip() if value not in (None, "") else None


def place_to_item(node, page_url):
    """Convert one schema.org place dict into a GeojsonPointItem (None if it has no usable data)."""
    address = node.get("address") or {}
    if isinstance(address, str):
        address = {"streetAddress": address}
    geo = node.get("geo") or {}
    if isinstance(geo, list):
        geo = geo[0] if geo else {}

    name = _text(node.get("name"))
    street = _text(address.get("streetAddress"))
    if not name and not street:
        return None

    url = node.get("url") or page_url
    ref = node.get("@id") or node.get("branchCode") or url
    if ref == page_url:  # several places on one page: make each ref unique
        ref = hashlib.sha1(f"{name}|{street}".encode("utf8")).hexdigest()[:16]

    return GeojsonPointItem(
        ref=str(ref),
        name=name,
        addr_full=street,
        street=street,
        city=_text(address.get("addressLocality")),
        state=_text(address.get("addressRegion")),
        postcode=_text(address.get("postalCode")),
        country=_text(address.get("addressCountry")),
        lat=geo.get("latitude"),
        lon=geo.get("longitude"),
        phone=node.get("telephone"),
        email=node.get("email"),
        website=page_url,
        store_url=url,
        opening_hours=_text(node.get("openingHours")),
        brand=_text(node.get("brand")),
    )


class StructuredDataSpider(scrapy.Spider):
    name = "structured_data"

    def __init__(self, urls=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.start_urls = [u.strip() for u in (urls or "").split(",") if u.strip()]
        if not self.start_urls:
            # Log instead of raising, so "run all spiders" scripts keep going.
            self.logger.error('No URLs given. Use: scrapy crawl %s -a urls="https://site/stores"', self.name)

    def parse(self, response):
        for block in response.xpath('//script[@type="application/ld+json"]/text()').getall():
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                self.logger.debug("Skipping invalid JSON-LD on %s", response.url)
                continue
            for node in _walk(data):
                if _types(node) & PLACE_TYPES:
                    item = place_to_item(node, response.url)
                    if item:
                        yield item
