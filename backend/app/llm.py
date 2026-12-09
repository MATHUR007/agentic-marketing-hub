"""LLM access via Groq. With no GROQ_API_KEY a deterministic mock runs the full pipeline offline."""
import json, os
from pathlib import Path

MODEL = os.getenv("MODEL", "openai/gpt-oss-120b")
SPECS = Path(__file__).resolve().parent.parent / "specs"

def spec(name: str) -> str:
    return (SPECS / f"{name}.md").read_text()

def call_json(role: str, payload: dict) -> dict:
    if not os.getenv("GROQ_API_KEY"):
        return _mock(role, payload)
    from groq import Groq
    r = Groq().chat.completions.create(
        model=MODEL, temperature=0.4, max_tokens=4000,
        extra_body={"reasoning_effort": "low"},
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": spec(role) + "\nReturn ONLY a valid JSON object."},
                  {"role": "user", "content": json.dumps(payload)}])
    return json.loads(r.choices[0].message.content)

def _mock(role, p):
    if role == "planner":
        names = [x["name"] for x in p["products"]] + [p["brand"]["name"]]
        return {"angle": "Build a running habit without the jargon",
                "key_messages": ["Recycled materials", "Comfortable daily training", "Start small"],
                "grounding": names}
    if role == "generator":
        return {"headline": "Start your running habit with Stride Flow",
                "body": "A 40% recycled upper and responsive foam for everyday runs. £95.", "cta": "Find your fit"}
    if role == "localiser":
        d, m = p["draft"], p["market"]["name"]
        return {k: f"[{m}] {v}" for k, v in d.items()}
    if role == "judge":
        return {"violations": []}
    raise ValueError(role)
