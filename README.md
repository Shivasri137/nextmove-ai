# NextMove — Alumnx Career Decision Agent

A proposed FDE Talent Hunt entry by **Shivasri**. This is a prototype for Alumnx AI Labs, not an official Alumnx service.

## Customer problem

A learner should not have to choose between an expensive training program and an uncertain job search based on a generic chatbot's recommendation. NextMove brings the supplied Alumnx knowledge base, actual Alumnx Jobs results, candidate-provided evidence and constraints into one decision workspace. A candidate can inspect the basis of a recommendation and compare a hypothetical change without silently changing their real situation.

## Run locally (Windows)

1. Install Python 3.12. Extract the ZIP. Open the extracted project folder.
2. Run `start_windows.bat` (double-click, or from a terminal). It creates a virtual environment, installs dependencies, copies `.env.example` to `.env` if absent, and starts the server.
3. Open http://127.0.0.1:8000. Click **Try synthetic walkthrough**. The sample profile and 4 illustrative listings are fictional, not current vacancies.
4. Stop the server with Ctrl+C. Configure your own credentials locally in `.env` and restart for live mode. Do not share them with anyone. No secrets are included in this project.

Alternatively, from PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On Linux/macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## Private configuration

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Your own Gemini API key or eligible contest credits |
| `GEMINI_MODEL` | Model ID available to your account; example value in .env.example |
| `ALUMNX_MCP_URL` | Your personal HTTPS Alumnx MCP link from [Alumnx Jobs](https://alumnx.com/jobs) → Google sign-in → Connect through MCP |
| `GEMINI_INPUT_USD_PER_MILLION` / `GEMINI_OUTPUT_USD_PER_MILLION` | Estimated pricing per model and billing plan; confirm rates and change to match your account. Blank = cost unavailable |
| `DATABASE_PATH` | SQLite database path; mount persistent storage in deployment |
| `SECURE_COOKIES` | true for public HTTPS; false only for local HTTP |
| `DEMO_PASSWORD` | Optional shared demo HTTP basic auth; username `demo`. Use HTTPS. Share test login securely with judges. |
| `MAX_REQUESTS_PER_SESSION_HOUR` / `MAX_REQUESTS_GLOBAL_HOUR` | In-process paid-request guard |

The integration badge indicates configuration, not verified provider connectivity. Never share personal MCP URL or Gemini key in GitHub, video, screenshots or the submitted architecture.

## Demonstration flow

- **Decision Studio:** load the clearly labeled fictional walkthrough. It reports an adjacent opening with evidence, and shows both Accelerator plans outside a ₹15,000 budget. Test ₹25,000, five weekday hours and Saturday availability; the baseline is unchanged while the comparison changes. Click commit only if those constraints are genuinely yours.
- **AI Advisor:** knowledge-based conversational chat, source receipts, previous conversations, resume upload (PDF or .docx), returned jobs with original links and per-query stages. With the API configured, generated claims are checked for exact KB source text and a second entailment judgment; otherwise the agent exposes source previews or bounded direct source text, and abstains when there is no support.
- **Opportunity evidence:** the résumé analysis separates skills listed from claims in project context. It extracts qualification claims and an experience hint (ask the user to confirm). Only recognized professional skills are sent to the resume search tool. Job cards distinguish explicit requirements, preferred skills and other mentions, with excerpts from both sides. Coverage is not a hiring probability. Target title terms are separate from claim coverage. No fake application links.
- **Concept checks:** curated learning questions, never represented as verified work experience.
- **Insights:** per-workspace category counts, measured model token usage/cost, per-query and conversation summaries, human feedback and AI-inferred sentiment separately, unresolved knowledge gaps and the sampled posting skill counts.
- **Evaluation Lab:** versioned, reproducible offline regression results and pending live acceptance gates.

## Technical choices

FastAPI, Python 3.12, SQLite, vanilla JavaScript/CSS/HTML, Gemini REST with explicit structured outputs, official MCP Python client (streamable HTTP and SSE fallback). No additional LLM orchestration framework is required for these bounded workflows; the routing policies are readable and testable. The compact, 20-passage supplied knowledge base is indexed via local lexical retrieval and a short explicit fact router; for this size it avoids an embedding service and per-retrieval cost. This is not a full-document production RAG system. A larger catalog should use managed ingestion with source anchors, semantic/hybrid retrieval and a held-out evaluation set.

The what-if engine deterministically checks listed fees, recommended weekday availability, advertised experience range, programming comfort and Saturday schedule. It operates on the same job snapshot and candidate evidence without an extra model or MCP call. Chat sentiment evaluation is separate, and can incur model tokens. The course fit label is not admission approval; a preferred placement-support plan is never a promise of a job.

See [architecture](docs/architecture.md), [acceptance checklist](docs/acceptance.md) and [video outline](docs/demo_script.md).

## Tests

From the project directory:

```bash
python -m unittest discover -s tests -v
python evals/run_eval.py
node --check static/app.js
```

Packaged offline results: **31/31 automated regression tests**, **32/32 curated top-5 passage checks** (lexical baseline 31/32), **19/19 deterministic evidence/decision checks**. The retrieval suite is authored alongside implementation, not held-out; it measures passage hits, not answer accuracy. External responses in tests are mocked. The report does not claim live Gemini/MCP integration, production readiness or job outcomes. Run live acceptance steps before submission.

Optional browser smoke test on a running local server:

```bash
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

## Deployment (after private live testing)

Use a host that supports Python/Docker, HTTPS, outbound access to Gemini and the official Alumnx MCP endpoint, and persistent storage. The included Dockerfile installs dependencies and serves the app on `$PORT` (default 8000). Do not put secrets in a Docker image, GitHub or the browser. Set the private environment variables in the platform's secret manager. Configure persistent storage at /app/storage (ensure the nonroot container user can write to it). Set SECURE_COOKIES=true for HTTPS. Prefer one application instance with the demo SQLite database and in-process rate limiter. Check the platform's actual available storage and networking; if storage is ephemeral, conversation history will not survive a redeploy.

Locally:

```bash
docker build -t alumnx-nextmove .
docker run --rm -p 8000:8000 --env-file .env -e DATABASE_PATH=/app/storage/nextmove.db -v nextmove-data:/app/storage alumnx-nextmove
```

Docker packaging is supplied but the container itself was not run here. Run it and verify the mounted volume permissions before deploying.

## Security and limitations

- Read-only MCP allowlist: `search_jobs_by_keyword` and `search_jobs_by_resume`. Never `post_job`. Tool schema discovered at runtime; the actual private server needs testing.
- No raw resume stored. PDF/DOCX parsed temporarily with size/page/decompression limits; basic contact redaction and short skill/qualification excerpts are stored in SQLite. Other identifiers may remain; use only your own or fictional resume. Raw file bytes are not sent to Gemini or MCP. Resume skill summary goes to your configured MCP.
- Session cookie is an opaque random identifier; conversations and analytics are session-scoped. Reset decision workspace separately from deleting conversations; old conversation receipts may still contain candidate claims until deleted. Clearing browser cookies loses local access to that session; no account recovery or global administrator analytics. Production would require authentication, roles, retention and deletion policy, encryption at rest, stronger upload validation, audit logs and distributed limits.
- No guaranteed correctness. Exact quotation checks reject fabricated quotations; separate Gemini entailment may itself err. Local fact rules are bounded, skill taxonomy finite, text extraction not OCR, Word supports DOCX not legacy .doc. Title terms and posting counts are limited to returned descriptions. External calls can fail safely rather than show invented jobs.
- Sentiment is an estimate, not proof of satisfaction; explicit human response takes precedence.
- Synthetic sample is not a live job market. Market counts represent the returned, deduplicated posting snapshot.
- User-facing front end checked statically; a real desktop and mobile browser smoke test is still required.

## Source and repository layout

Official [Participant Guide](https://docs.google.com/document/d/1A3hEAn0YzPu7wB-AS7Zqxe4izVH5P_uM_ogwtZ5ykTE/edit?usp=sharing) and [Alumnx Knowledge Base](https://docs.google.com/document/d/12lz4L7rbOod86ouZ_ir5pd_uwySbnuw6uUKwNaZcd84/edit?usp=sharing). `data/knowledge.json` is a paraphrased, topic-organized working extraction. Check amendments to the source against it before the live demo; the Participant Guide takes precedence for contest dates.

```
app/       API, routing, retrieval, model adapter, tool adapter, decision and store
static/    responsive chat, Decision Studio, analytics and Evaluation Lab
data/      sourced KB paraphrases, synthetic jobs, curated concept questions
evals/     offline benchmark and generated report
tests/     unit/API regression suite, optional browser smoke
docs/      architecture, demo script, acceptance checklist, fictional resume
```
