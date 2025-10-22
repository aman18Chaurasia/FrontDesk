Frontdesk Engineering Test — Human-in-the-Loop AI Supervisor

Overview

This is a small, locally running system that simulates an AI receptionist with human-in-the-loop escalation. It uses FastAPI + SQLite for a simple, reliable stack, and includes:

- Simulated AI agent that “receives calls,” answers from a knowledge base, or escalates
- Help request lifecycle: Pending → Resolved or Unresolved (on timeout)
- Simple admin UI to view/respond to requests and see learned answers
- Automatic follow-up to the original customer upon supervisor response
- Automatic knowledge base updates when supervisors answer

Why not LiveKit? LiveKit integration is stubbed with a simulator module and clear extension points. In this environment, packages are installed locally; you can wire real LiveKit events to the same agent entry points (see `app/agent/livekit_sim.py` and notes below).

Quick Start

1) Install dependencies

```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) Run the server

```bash
uvicorn app.main:app --reload
```

3) Open the admin UI

- Admin panel: http://localhost:8000/admin
- Learned answers: http://localhost:8000/admin/knowledge

4) Simulate a call

Use the built-in simulation endpoint or the script:

- Endpoint (POST JSON): `POST /simulate_call` with body `{ "customer": "+15551234567", "question": "Do you offer balayage?" }`
- Script:
```bash
python scripts/simulate_call.py "Do you offer balayage?" "+15551234567"
```

Design Summary

- Data model (SQLite via SQLAlchemy):
  - Customer: id, phone
  - KnowledgeItem: id, question, answer, created_at
  - HelpRequest: id, customer_id, question, status [pending|resolved|unresolved], created_at, resolved_at, supervisor_answer (nullable)
- Services:
  - KnowledgeService: exact match lookup, add/update answers
  - HelpRequestService: create pending, resolve, timeout sweeper
- Agent flow:
  - On incoming call/question, try knowledge base exact match, then fuzzy token match (see below)
  - If known: respond (log/console) and return answer
  - If unknown: tell caller “checking with supervisor,” create pending request, log “text to supervisor”
  - When supervisor answers via admin UI: resolve, immediately “text” the customer with the answer, and save to KB
- Timeout handling: background worker marks pending requests as `unresolved` after `HELP_REQUEST_TIMEOUT_MINUTES` (default 60)
- Scaling notes:
  - SQLite → swap to Postgres (same SQLAlchemy models). Background sweeper can move to a durable scheduler/queue (e.g., Celery/Redis)
  - HelpRequests indexed by status/created_at for batch views; pagination added easily to endpoints/UI
  - Knowledge lookups can move from exact-match → embeddings/semantic search. The service interface remains stable.

Project Structure

```
app/
  agent/
    agent.py               # core agent decisions
    livekit_sim.py         # LiveKit integration points + simulator
  routes/
    api.py                 # JSON endpoints (simulate call, APIs)
    admin.py               # admin UI routes
  services/
    help_requests.py       # lifecycle + notifications
    knowledge.py           # KB lookups and updates
  templates/
    admin/*.html           # simple admin pages
  db.py                    # SQLAlchemy engine/session
  models.py                # ORM models
  schemas.py               # Pydantic schemas
  settings.py              # configuration
  main.py                  # FastAPI app + background worker
scripts/
  simulate_call.py         # convenience CLI to simulate calls
requirements.txt
README.md
```

Admin UI

- `GET /admin` — Pending/Resolved/Unresolved lists
- `GET /admin/request/{id}` — Request details + answer form
- `POST /admin/request/{id}/answer` — Submit supervisor answer
- `GET /admin/knowledge` — Learned answers list

LiveKit Notes

- This repo includes a small `livekit_sim.py` showing how to connect real LiveKit events to `agent.handle_incoming_question(...)`. For the test, we simulate calls via HTTP/CLI.
- To integrate real LiveKit later, create a room and forward transcript/DTMF events to the same agent method. Responses should be played back via TTS in LiveKit. The help request creation remains identical.

Environment Variables (optional)

- `DATABASE_URL` — default `sqlite:///./frontdesk.db`
- `HELP_REQUEST_TIMEOUT_MINUTES` — default `60`
- `KB_FUZZY_MATCH_THRESHOLD` — default `0.45` (0–1). Lower means more aggressive fuzzy matches.

What’s Next / Improvements

- Add semantic KB lookup with embeddings for fuzzy matches
- Add supervisor notifications via actual SMS/webhook queues
- Add auth for admin UI (basic auth or SSO)
- Add pagination and filters for large volumes
- Replace in-process sweeper with durable scheduler/worker

Fuzzy Matching Details

- If no exact match is found, the agent computes a lightweight similarity score using token overlap (Jaccard/coverage), sequence similarity, and a small substring bonus.
- This allows queries like "discount" or "retail discount" to match stored Q/A such as "Do you offer discount?".
- Tune with `KB_FUZZY_MATCH_THRESHOLD` if matches are too strict or too lenient.

License

For evaluation purposes only.
