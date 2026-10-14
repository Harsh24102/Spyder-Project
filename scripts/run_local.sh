#!/usr/bin/env bash
# Run every spider and save each one's results as <spider>.csv
# (spiders that need arguments, such as structured_data, should be run on their own)
set -e
for spider in $(pipenv run scrapy list); do
  pipenv run scrapy crawl "$spider" -O "$spider.csv"
done
