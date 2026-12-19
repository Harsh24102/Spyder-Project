# 🕸️ Spyder Project — Location Data Scraping Pipeline (Scrapy)

![Python](https://img.shields.io/badge/Python-Scrapy-3776AB?logo=python&logoColor=white)
![GeoJSON](https://img.shields.io/badge/Output-GeoJSON-2E7D32)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![Internship](https://img.shields.io/badge/Internship-HERE%20Technologies-48DAD0)

A **Scrapy** pipeline that collects points of interest (stores, branches, fuel stations) from
public websites and exports them as clean **GeoJSON**, built during my Data Engineer internship
at **HERE Technologies**.

> Built on the open-source **[All The Places](https://github.com/alltheplaces/alltheplaces)**
> framework, which the item model, pipelines, exporters and data format (`DATA_FORMAT.md`) come
> from. Credit to its contributors; see their repository for its licence.

## What it does

- **Spider** `structured_data` reads store-locator pages that publish schema.org **JSON-LD**
  (`Store`, `LocalBusiness`, `GasStation`, …) and returns one item per location: name, address,
  city, state, PIN/postcode, coordinates, phone, email, opening hours.
- **Pipelines** normalise phone numbers and emails, drop duplicates, and tag each item with the
  spider name.
- **Exporters** write a GeoJSON `FeatureCollection` (`.geojson`) or line-delimited GeoJSON.
- **Crawls politely:** obeys `robots.txt`, identifies itself in the user agent, waits between
  requests and uses AutoThrottle.

## Sample output

[`examples/sample_output.geojson`](examples/sample_output.geojson) is a real run of the spider
against [`examples/demo_store_locator.html`](examples/demo_store_locator.html), a store-locator page
for a **fictional** chain with 20 outlets across India. Open the GeoJSON file on GitHub to see the
points on a map. Each feature looks like this:

```json
{
  "type": "Feature",
  "properties": {
    "name": "Demo Chai Co. Noida",
    "addr:street": "Shop 10, Main Market",
    "addr:city": "Noida",
    "addr:state": "Uttar Pradesh",
    "addr:postcode": "201301",
    "phones": {"Store": ["919853464097"]},
    "operatingHours": {"Store": "Mo-Su 08:00-22:00"}
  },
  "geometry": {"type": "Point", "coordinates": [77.30803, 28.56659]}
}
```

Reproduce it offline:

```bash
scrapy crawl structured_data -a urls="file://$PWD/examples/demo_store_locator.html" -O my_output.geojson
```

## Project structure

```
scrapy.cfg              Scrapy project config
locations/
  settings.py           crawl settings (robots.txt, delays, pipelines, exporters)
  items.py              GeojsonPointItem (the fields of one location)
  pipelines.py          normalisation, de-duplication, spider tagging
  exporters.py          GeoJSON / line-delimited GeoJSON output
  operations.py         phone and email clean-up
  opening_hours.py      opening-hours normalisation (Russian day names → OSM format)
  categories.py         place category list
  extensions.py         writes crawl stats to a JSON file
  spiders/
    structured_data.py  generic JSON-LD store-locator spider
tests/                  pytest tests (run offline)
examples/               fictional locator page + the GeoJSON the spider produced from it
scripts/                Docker entry point and helpers to run all spiders
Dockerfile, Pipfile     environment
```

## Run it

```bash
git clone https://github.com/Harsh24102/Spyder-Project.git
cd Spyder-Project
pip install -r requirements.txt    # or: pipenv install

python -m pytest                   # 6 offline tests
scrapy list                        # available spiders
scrapy crawl structured_data -a urls="https://example.com/store-locator" -O stores.geojson
```

Only crawl sites whose terms of use allow it.

## Fixes (Oct 2026)

- **Project could not start:** Scrapy expects a `locations` package (`scrapy.cfg`, imports,
  `Dockerfile`), but the files sat in the repository root and there were no spiders. Files moved
  into `locations/` and a working spider added.
- **GeoJSON export wrote plain JSON:** the exporters overrode a method current Scrapy no longer
  calls. Fixed, and coordinates of 0 are no longer dropped.
- **Normalisation:** a single phone string was split into characters and emails became nested
  lists. Both fixed; the pipeline is now switched on.
- **Settings:** now obeys `robots.txt` with an honest user agent (was ignoring robots.txt and
  posing as Chrome); quieter logging.
- **Scripts:** `run.sh` had Windows line endings and failed in the Linux container;
  `run_local.sh` contained Windows batch syntax. Both fixed.

## What I worked on

Writing and testing spiders, cleaning scraped fields into the standard format, and collaborating
through GitLab, Trello and Slack in an agile team.

**Tech:** Python · Scrapy · GeoJSON · Docker · Pipenv · pytest · GitLab
