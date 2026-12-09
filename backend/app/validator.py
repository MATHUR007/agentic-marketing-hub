"""Three validation layers: brand rules, fact check against the knowledge graph, LLM brand-voice judge."""
import re
from .llm import call_json

def norm(s: str) -> str:
    for a, b in (("\u2011", "-"), ("\u2010", "-"), ("\u202f", " "), ("\u00a0", " ")):
        s = s.replace(a, b)
    return s

def _items(draft, outputs):
    items = [("draft (en)", "en", draft)] + [(f"{m} output", m[:2].lower(), o) for m, o in outputs.items()]
    return [(l, lang, norm(" ".join(str(o.get(k, "")) for k in ("headline", "body", "cta"))), o) for l, lang, o in items]

def rule_check(draft, outputs, rules):
    found = []
    for label, lang, blob, o in _items(draft, outputs):
        for r in rules:
            if r.get("lang") not in (None, lang):
                continue
            if r["kind"] == "banned_phrase" and r["value"].lower() in blob.lower():
                found.append({"layer": "rules", "where": label, "rule": r["name"],
                              "detail": f'contains banned phrase "{r["value"]}"'})
            if r["kind"] == "max_headline_chars" and len(o.get("headline", "")) > r["value"]:
                found.append({"layer": "rules", "where": label, "rule": r["name"],
                              "detail": f'headline is {len(o["headline"])} chars (max {r["value"]})'})
    return found

SP = r"[\s\u202f\u00a0]*"
MONEY = re.compile(rf"(?:(?P<c1>[£€$]){SP}(?P<a1>\d[\d.,]*)|(?P<a2>\d[\d.,]*){SP}(?P<c2>[£€$]|EUR|GBP|USD))")
PCT = re.compile(rf"(\d+(?:[.,]\d+)?){SP}%")
_num = lambda s: float(s.strip(".,").replace(",", "."))

def fact_check(draft, outputs, kg):
    """Every price and percentage must exist in the knowledge graph. Prices stay in GBP (no conversion)."""
    prices = {float(p["price_gbp"]) for p in kg["products"] if "price_gbp" in p}
    pcts = {float(x) for p in kg["products"] for f in p.get("features", []) for x in re.findall(r"(\d+)\s*%", f)}
    found = []
    for label, _, blob, _o in _items(draft, outputs):
        for m in MONEY.finditer(blob):
            cur, amt = m.group("c1") or m.group("c2"), _num(m.group("a1") or m.group("a2"))
            if cur not in ("£", "GBP"):
                found.append({"layer": "fact_check", "where": label, "rule": "Currency",
                              "detail": f'"{m.group(0).strip()}" is not GBP. Prices must not be converted'})
            elif amt not in prices:
                found.append({"layer": "fact_check", "where": label, "rule": "Price",
                              "detail": f"£{amt:g} matches no product price (known: {', '.join(f'£{p:g}' for p in sorted(prices))})"})
        for m in PCT.finditer(blob):
            if _num(m.group(1)) not in pcts:
                found.append({"layer": "fact_check", "where": label, "rule": "Unverified figure",
                              "detail": f'"{m.group(0).strip()}" is not in the product data'})
    return found

def validate(draft, outputs, kg):
    violations = rule_check(draft, outputs, kg["rules"]) + fact_check(draft, outputs, kg)
    verdict = call_json("judge", {"tone": kg["tone"],
                                  "texts": {l: o for l, _, _, o in _items(draft, outputs)}})
    violations += [{"layer": "llm_judge", **v} for v in verdict.get("violations", [])]
    return {"passed": not violations, "violations": violations}
