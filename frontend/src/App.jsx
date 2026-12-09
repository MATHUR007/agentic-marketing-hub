import { useRef, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const STAGES = [["planner", "Plan"], ["generator", "Write"], ["localiser", "Localise"], ["validator", "Check"]];
const STATE_TEXT = { running: "Working", done: "Done", passed: "Passed", failed: "Found problems" };
const LAYER = { rules: "Brand rule", fact_check: "Fact check", llm_judge: "Tone judge" };
const DEFAULT_BRIEF = "Launch campaign for Stride Flow aimed at urban beginners";

export default function App() {
  const [brief, setBrief] = useState(DEFAULT_BRIEF);
  const [stress, setStress] = useState(true);
  const [events, setEvents] = useState([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState(null);
  const [runId, setRunId] = useState(null);
  const [edited, setEdited] = useState(null);
  const [decision, setDecision] = useState(null);
  const [audit, setAudit] = useState(null);
  const es = useRef(null);

  const latest = {};
  events.forEach((e) => { if (STAGES.some(([k]) => k === e.agent)) latest[e.agent] = e; });
  const result = events.find((e) => e.agent === "result")?.data;
  const failures = events.filter((e) => e.agent === "validator" && e.status === "failed");
  const staged = events.some((e) => e.agent === "generator" && e.data?.staged);
  const outputs = edited || result?.outputs;

  function start() {
    es.current?.close();
    setEvents([]); setError(null); setRunId(null); setEdited(null); setDecision(null); setAudit(null);
    setRunning(true);
    const src = new EventSource(`${API}/api/run?brief=${encodeURIComponent(brief)}&stress=${stress}`);
    es.current = src;
    src.onmessage = (m) => {
      const e = JSON.parse(m.data);
      if (e.agent === "run" && e.status === "started") return setRunId(e.data.run_id);
      if (e.agent === "run") { setError(e.data); src.close(); return setRunning(false); }
      setEvents((p) => [...p, e]);
      if (e.agent === "result") { src.close(); setRunning(false); }
    };
    src.onerror = () => { src.close(); setRunning(false); setError((p) => p || "Lost connection to the API. Check that the backend is running."); };
  }

  async function decide(action) {
    const res = await fetch(`${API}/api/runs/${runId}/decision`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, edited: action === "edit" ? edited : null }) });
    if (!res.ok) return setError("Could not save your decision.");
    setDecision((await res.json()).status);
    setAudit(await (await fetch(`${API}/api/runs/${runId}/audit`)).json());
  }

  const setField = (market, key, value) =>
    setEdited((p) => ({ ...p, [market]: { ...p[market], [key]: value } }));

  return (
    <main>
      <header>
        <h1>Stride campaign desk</h1>
        <p>Four agents turn a brief into localised copy. A validator checks every claim against the product data before a person approves it.</p>
      </header>

      <section className="panel brief">
        <label htmlFor="brief">Campaign brief</label>
        <textarea id="brief" rows={3} value={brief} onChange={(e) => setBrief(e.target.value)} />
        <label className="check">
          <input type="checkbox" checked={stress} onChange={(e) => setStress(e.target.checked)} />
          <span><b>Stress test</b>: start from a flawed draft with banned claims and a wrong price, so you can watch the validator catch it and the writer fix it.</span>
        </label>
        <button className="primary" onClick={start} disabled={running || brief.trim().length < 10}>
          {running ? "Running agents" : "Run pipeline"}
        </button>
      </section>

      {error && <p role="alert" className="error">{error}</p>}

      <ol className="stages" aria-label="Pipeline progress">
        {STAGES.map(([key, name]) => {
          const e = latest[key];
          return (
            <li key={key} className={`stage ${e?.status || "idle"}`}>
              <span className="dot" aria-hidden="true" />
              <b>{name}</b>
              <small>{e ? STATE_TEXT[e.status] : "Waiting"}{e?.attempt > 0 ? `, retry ${e.attempt}` : ""}</small>
            </li>
          );
        })}
      </ol>

      {failures.map((f) => (
        <section key={f.attempt} className="panel fail">
          <h2>Attempt {f.attempt + 1} failed validation</h2>
          {staged && f.attempt === 0 && <p className="note">This first draft was staged by stress test mode.</p>}
          <ul>
            {f.data.violations.map((v, i) => (
              <li key={i}><span className="tag">{LAYER[v.layer] || v.layer}</span> <b>{v.where}</b>: {v.detail}</li>
            ))}
          </ul>
          <p className="note">Sent back to the writer with these violations as feedback.</p>
        </section>
      ))}

      {result && (
        <section className="panel">
          <h2>{result.escalated ? "Needs a human: the checks still fail" : "Passed all checks"}</h2>
          <p className="note">
            {result.attempts === 1 ? "Passed on the first attempt." : `Fixed automatically after ${result.attempts} attempts.`} Angle: {result.plan.angle}
          </p>
          <div className="markets">
            {Object.entries(outputs).map(([market, o]) => (
              <article key={market} className="copy">
                <h3>{market}</h3>
                {edited ? (
                  <>
                    <input aria-label={`${market} headline`} value={o.headline} onChange={(e) => setField(market, "headline", e.target.value)} />
                    <textarea aria-label={`${market} body`} rows={6} value={o.body} onChange={(e) => setField(market, "body", e.target.value)} />
                    <input aria-label={`${market} call to action`} value={o.cta} onChange={(e) => setField(market, "cta", e.target.value)} />
                  </>
                ) : (
                  <>
                    <p className="headline">{o.headline}</p>
                    <p>{o.body}</p>
                    <p className="cta">{o.cta}</p>
                  </>
                )}
              </article>
            ))}
          </div>
          <div className="grounding">
            <b>Grounded in</b>
            {result.plan.grounding.map((g) => <span key={g} className="chip">{g}</span>)}
          </div>

          {!decision ? (
            <div className="actions">
              <button className="primary" onClick={() => decide(edited ? "edit" : "approve")}>{edited ? "Save edits" : "Approve"}</button>
              {!edited && <button onClick={() => setEdited(structuredClone(result.outputs))}>Edit copy</button>}
              {edited && <button onClick={() => setEdited(null)}>Cancel edit</button>}
              <button onClick={() => decide("reject")}>Reject</button>
            </div>
          ) : (
            <p className="logged" role="status">
              Decision logged: {decision}. {audit && `${audit.events.length} agent steps and ${audit.decisions.length} decision saved to the audit trail.`}
            </p>
          )}
        </section>
      )}
    </main>
  );
}
