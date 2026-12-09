"""Orchestrator: plan -> generate -> localise -> validate, with a capped revise loop."""
from .llm import call_json
from .validator import validate

# Stress-test mode: a deliberately flawed first draft, clearly flagged as staged in the event stream.
STAGED = {"headline": "The fastest shoe ever, guaranteed to transform your run",
          "body": "Stride Flow is now only £79 and makes you 60% faster. Guaranteed.", "cta": "Buy now"}

def ev(agent, status, attempt=0, data=None):
    return {"agent": agent, "status": status, "attempt": attempt, "data": data}

def run_pipeline(brief: str, kg: dict, max_retries: int = 2, stress: bool = False):
    yield ev("planner", "running")
    plan = call_json("planner", {"brief": brief, "brand": kg["brand"],
                                 "products": kg["products"], "audience": kg["audience"]})
    yield ev("planner", "done", 0, plan)

    feedback, draft, outputs, report = [], None, {}, None
    for attempt in range(max_retries + 1):
        yield ev("generator", "running", attempt)
        staged = stress and attempt == 0
        draft = dict(STAGED) if staged else call_json(
            "generator", {"plan": plan, "tone": kg["tone"], "feedback": feedback})
        yield ev("generator", "done", attempt, {**draft, "staged": True} if staged else draft)

        outputs = {}
        for m in kg["markets"]:
            yield ev("localiser", "running", attempt, {"market": m["name"]})
            outputs[m["name"]] = call_json("localiser", {"draft": draft, "market": m, "products": kg["products"]})
        yield ev("localiser", "done", attempt, outputs)

        yield ev("validator", "running", attempt)
        report = validate(draft, outputs, kg)
        yield ev("validator", "passed" if report["passed"] else "failed", attempt, report)
        if report["passed"]:
            break
        feedback = report["violations"]

    yield ev("result", "needs_review", attempt, {
        "plan": plan, "draft": draft, "outputs": outputs, "validation": report,
        "attempts": attempt + 1, "escalated": not report["passed"], "stress_test": stress})
