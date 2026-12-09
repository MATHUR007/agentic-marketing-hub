# Agentic Marketing Workflow Hub
Multi-agent pipeline (Planner → Generator → Localiser → Validator) that turns a campaign brief into
brand-safe, localised copy. A two-layer validator (rules + LLM judge) sends violations back for automatic
revision (max 2 retries) before a human approves. Fictional brand: Stride.

## Run the backend
1. Create a Supabase/Postgres DB, run `db/schema.sql` then `db/seed.sql`.
2. `cd backend && cp .env.example .env` (fill DATABASE_URL; leave GROQ_API_KEY empty for mock mode)
3. `pip install -r requirements.txt && uvicorn app.main:app --reload`
4. `python tests/test_pipeline.py`

Stream a run: `GET /api/run?brief=...` (server-sent events). Approve: `POST /api/runs/{id}/decision`.
Agent task specs live in `backend/specs/`.

## Run the frontend
```
cd frontend && cp .env.example .env && npm install && npm run dev
```
Open http://localhost:5173 (backend must be running on :8000). Tick "Stress test" to watch the validator catch a staged flawed draft and the writer fix it.

## Validation layers
1. Brand rules (banned phrases per language, headline length) 2. Fact check (every price and % must exist in the knowledge graph; prices stay in GBP) 3. LLM tone judge.
