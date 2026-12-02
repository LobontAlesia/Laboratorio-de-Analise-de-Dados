"""Paths, constants and the DuckDB connection shared by all steps."""
from pathlib import Path
import duckdb
ROOT = Path(__file__).resolve().parents[1]
RAW, INT, PRO, OUT = ROOT/'data/raw', ROOT/'data/interim', ROOT/'data/processed', ROOT/'outputs'
TZ = 'Europe/Lisbon'
LAT0, LON0 = 38.74, -9.15                 # origin of the local projection (metres)
KX, KY = 86820.0, 111000.0                # m per degree at 38.74 N
LUZ = (38.7527, -9.1847)
p = lambda x: x.as_posix()
def con():
    c = duckdb.connect()
    c.execute("set memory_limit='3GB'; set threads=6; set TimeZone='UTC'; set preserve_insertion_order=false")
    c.execute(f"set temp_directory='{p(INT/'_tmp')}'")
    return c
# UTC (naive) -> Lisbon time (naive), with daylight saving handled correctly
def local(col): return f"(({col}) AT TIME ZONE 'UTC') AT TIME ZONE '{TZ}'"
