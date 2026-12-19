"""Run with:  pytest   (from the repository root)"""
import io
import json

from scrapy.http import HtmlResponse

from locations.exporters import GeoJsonExporter, point_geometry
from locations.items import GeojsonPointItem
from locations.operations import extract_email, extract_phone
from locations.pipelines import NormalizationPipeline
from locations.spiders.structured_data import StructuredDataSpider

PAGE = """<html><head>
<script type="application/ld+json">
{"@context": "https://schema.org", "@graph": [
  {"@type": "GasStation", "name": "CNG Station Sector 18", "telephone": "+91 120-4567890",
   "address": {"@type": "PostalAddress", "streetAddress": "Plot 5, Sector 18",
               "addressLocality": "Noida", "addressRegion": "Uttar Pradesh",
               "postalCode": "201301", "addressCountry": "IN"},
   "geo": {"@type": "GeoCoordinates", "latitude": 28.5708, "longitude": 77.3261}},
  {"@type": "Store", "name": "Equator Shop", "address": "1 Zero Road",
   "geo": {"latitude": 0.0, "longitude": 0.0}},
  {"@type": "Organization", "name": "Head office (not a place)"}
]}
</script>
<script type="application/ld+json">{ not valid json </script>
</head><body></body></html>"""


class FakeSpider:
    name = "test"


def crawl_fixture():
    spider = StructuredDataSpider(urls="https://example.com/stores")
    response = HtmlResponse(url="https://example.com/stores", body=PAGE.encode(), encoding="utf-8")
    return list(spider.parse(response))


def test_spider_reads_places_from_json_ld():
    items = crawl_fixture()
    assert [i["name"] for i in items] == ["CNG Station Sector 18", "Equator Shop"]
    first = items[0]
    assert first["city"] == "Noida" and first["postcode"] == "201301"
    assert first["lat"] == 28.5708 and first["lon"] == 77.3261
    assert items[0]["ref"] != items[1]["ref"]


def test_operations():
    assert extract_phone("+91 (120) 456-7890") == "911204567890"
    assert extract_email("[x] a.b@mail.com, c@d.in") == ["a.b@mail.com", "c@d.in"]


def test_normalization_handles_strings_and_flattens_emails():
    item = GeojsonPointItem(phone="+91 120-4567890", email=["write to a@b.com or c@d.com", None])
    item = NormalizationPipeline().process_item(item, FakeSpider())
    assert item["phone"] == ["911204567890"]          # was split into single characters
    assert item["email"] == ["a@b.com", "c@d.com"]     # was a list of lists


def test_point_geometry_keeps_zero_and_rejects_bad_values():
    assert point_geometry({"lat": 0.0, "lon": 0.0}) == {"type": "Point", "coordinates": [0.0, 0.0]}
    assert point_geometry({"lat": "abc", "lon": 1}) is None
    assert point_geometry({"lat": 95, "lon": 1}) is None
    assert point_geometry({"lat": None, "lon": 1}) is None


def test_geojson_exporter_writes_valid_feature_collection():
    buf = io.BytesIO()
    exporter = GeoJsonExporter(buf)
    exporter.start_exporting()
    for item in crawl_fixture():
        exporter.export_item(item)
    exporter.finish_exporting()
    data = json.loads(buf.getvalue().decode("utf8"))
    assert data["type"] == "FeatureCollection"
    assert len(data["features"]) == 2
    assert data["features"][0]["geometry"]["coordinates"] == [77.3261, 28.5708]


def test_example_page_yields_all_demo_stores():
    from pathlib import Path
    page = Path(__file__).resolve().parent.parent / "examples" / "demo_store_locator.html"
    spider = StructuredDataSpider(urls="https://example.com/demo")
    response = HtmlResponse(url="https://example.com/demo", body=page.read_bytes(), encoding="utf-8")
    items = list(spider.parse(response))
    assert len(items) == 20
    assert all(i["lat"] and i["lon"] and i["postcode"] for i in items)
