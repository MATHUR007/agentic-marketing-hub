"""Knowledge graph access (entities + relations in PostgreSQL)."""
import os

def connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)

def load_kg() -> dict:
    with connect() as c:
        rows = c.execute("select id, type, name, attrs from entities").fetchall()
    by = lambda t: [{"name": r["name"], **r["attrs"]} for r in rows if r["type"] == t]
    return {"brand": by("brand")[0], "products": by("product"), "audience": by("audience"),
            "tone": by("tone")[0], "rules": [r["attrs"] | {"name": r["name"]} for r in rows if r["type"] == "rule"],
            "markets": by("market")}
