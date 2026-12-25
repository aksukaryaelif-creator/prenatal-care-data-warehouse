#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 generate_synthetic.py
python3 etl_warehouse.py
sqlite3 -header -column data/prenatal_dw.sqlite < queries.sql
