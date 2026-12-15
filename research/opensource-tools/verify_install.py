from importlib.metadata import version
from decimal import Decimal
from pathlib import Path
import tempfile
import duckdb
import dlt
import pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import Naive

for name in ("duckdb", "dlt", "statsforecast"):
    print(f"{name}=={version(name)}", flush=True)

with duckdb.connect() as con:
    rows = con.execute("""
        SELECT p.event_id, q.price FROM (VALUES (1, 100), (2, 100)) AS p(event_id, ts)
        ASOF LEFT JOIN (VALUES (1, 90, 1.8), (1, 101, 2.1), (2, 101, 3.0)) AS q(event_id,ts,price)
        ON p.event_id = q.event_id AND p.ts > q.ts ORDER BY p.event_id
    """).fetchall()
assert rows[0] == (1, Decimal("1.8")) and rows[1] == (2, None), rows
print("PASS DuckDB: no future-vintage quote joined", flush=True)

with tempfile.TemporaryDirectory() as tmp:
    f = Path(tmp) / "verify.duckdb"
    p = dlt.pipeline(pipeline_name="offline_smoke", pipelines_dir=tmp,
                    destination=dlt.destinations.duckdb(str(f)), dataset_name="offline_smoke")
    def resource(rows):
        return dlt.resource(rows, name="fixtures", primary_key="id",
                            write_disposition="merge")
    p.run(resource([{"id": 1, "goals": 0}]))
    p.run(resource([{"id": 1, "goals": 1}, {"id": 2, "goals": 2}]))
    with p.sql_client() as client:
        with client.execute_query("SELECT id, goals FROM fixtures ORDER BY id") as cursor:
            assert cursor.fetchall() == [(1, 1), (2, 2)]
print("PASS dlt: local merge loaded, updated and did not duplicate IDs", flush=True)

df = pd.DataFrame({"unique_id":"demo","ds":pd.date_range("2024-01-01", periods=14),
                   "y":list(range(14))})
cv = StatsForecast(models=[Naive()],freq="D",n_jobs=1).cross_validation(df=df,h=2,n_windows=2)
assert len(cv) == 4 and (cv["ds"] > cv["cutoff"]).all()
assert cv.groupby("cutoff")["Naive"].nunique().eq(1).all()
print("PASS StatsForecast: two non-leaking rolling windows", flush=True)
