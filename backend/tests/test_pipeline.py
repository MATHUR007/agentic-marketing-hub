import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.pop("GROQ_API_KEY", None)
from app.pipeline import run_pipeline
from app.validator import fact_check, rule_check

KG = {"brand": {"name": "Stride"}, "tone": {"voice": "warm"}, "audience": [],
      "products": [{"name": "Stride Flow", "price_gbp": 95, "features": ["40% recycled upper"]}],
      "rules": [{"name": "No guarantees", "kind": "banned_phrase", "value": "guaranteed", "lang": "en"},
                {"name": "No superlatives", "kind": "banned_phrase", "value": "fastest", "lang": "en"},
                {"name": "No slang: eco-chic", "kind": "banned_phrase", "value": "eco-chic", "lang": "en"},
                {"name": "Headline length", "kind": "max_headline_chars", "value": 60}],
      "markets": [{"name": "en-GB"}, {"name": "de-DE"}]}
verdicts = lambda evs: [(e["attempt"], e["status"]) for e in evs if e["agent"] == "validator" and e["status"] != "running"]

def test_clean_run_passes_first_time():
    assert verdicts(run_pipeline("Launch campaign", KG)) == [(0, "passed")]

def test_stress_mode_fails_then_passes():
    events = list(run_pipeline("Launch campaign", KG, stress=True))
    assert verdicts(events) == [(0, "failed"), (1, "passed")]
    rules = {v["rule"] for v in next(e for e in events if e["status"] == "failed")["data"]["violations"]}
    assert {"No guarantees", "No superlatives", "Price", "Unverified figure"} <= rules
    assert next(e for e in events if e["agent"] == "generator" and e["status"] == "done")["data"]["staged"]
    assert events[-1]["data"]["attempts"] == 2 and not events[-1]["data"]["escalated"]

def test_german_euro_price_is_caught():
    out = {"de-DE": {"headline": "Los geht's", "body": "Zum Preis von\u202f95\u202f\u20ac erhältlich.", "cta": "x"}}
    v = fact_check({"headline": "a", "body": "£95", "cta": "b"}, out, KG)
    assert [x["rule"] for x in v] == ["Currency"]

def test_nonbreaking_hyphen_slang_is_caught():
    out = {"en-GB": {"headline": "Touch of Eco\u2011Chic", "body": "x", "cta": "y"}}
    assert rule_check({"headline": "a", "body": "b", "cta": "c"}, out, KG["rules"])[0]["rule"] == "No slang: eco-chic"

def test_escalates_when_retries_exhausted():
    import app.llm as llm
    orig = llm._mock
    llm._mock = lambda role, p: ({"headline": "guaranteed", "body": "x", "cta": "y"} if role == "generator" else orig(role, p))
    try:
        r = list(run_pipeline("brief for testing", KG, max_retries=1))[-1]["data"]
    finally:
        llm._mock = orig
    assert r["escalated"] and r["attempts"] == 2

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("all tests passed")
