# Architecture and process flow

**Candidate:** Shivasri — proposed implementation, Alumnx AI FDE Talent Hunt.

![NextMove architecture](architecture.png)

1. Original responsive web UI calls FastAPI with an opaque private-browser session cookie.
2. The request router distinguishes knowledge-based questions, read-only job search, resume upload, and constrained what-if questions. Conversation history is loaded from SQLite; only bounded context is shared with the model.
3. Knowledge path: retrieve up to five source passages using lexical scoring plus explicit FAQ/numbered-week routing. Gemini proposes structured claims with exact quotes; deterministic quote validation and a separate entailment pass withhold unsupported claims. Return source receipts or abstain. Model failure yields a labeled source preview, not a fabricated answer.
4. Resume/job path: validate PDF or DOCX; extract professional skill, experience and qualification claims; retain short excerpts after basic redaction. Send only the recognized skill summary to the MCP resume search tool or user keyword to the keyword tool. Discover tool schema, allowlist read-only search, normalize actual returned links, deduplicate, extract recognized required/preferred/mentioned skills, rank by claim coverage and explicit gaps; expose title-term alignment and candidate receipts.
5. Decision path: combine candidate-confirmed budget/time/programming/experience/Saturday schedule, real or labeled synthetic job snapshot, recognized evidence and supplied course facts. Evaluate constraint rows, gaps and course curriculum mapping; provide alternative paths. What-if recomputes on an unchanged snapshot and never mutates baseline until explicit commit.
6. Observability: per-stage measured Gemini usage (including reported reasoning tokens in output), estimated costs using configurable rates, status and latency; persist each exchange, human feedback or AI-inferred sentiment. Dashboard is session-scoped.
7. Evaluation Lab compares original lexical retrieval and enhanced routing and exposes decision/evidence regression cases. Live provider testing is a separate acceptance gate.

## Trade-offs

- Python and deterministic rules maximize implementation clarity and reproducibility under the short deadline. LLM handles language, the explicit engine handles calculations, evidence receipts and state.
- Small KB corpus: local lexical index and direct routing avoid embedding/service costs. For scale, add document ingestion with provenance, hybrid retrieval, held-out test questions, review flow and monitoring.
- SQLite deliberately limits operational overhead. Production: proper identity and roles, encrypted storage, data retention and deletion policies, distributed queues, rate limits, secret rotation, observability and load tests.
- Read-only integration and evidence-focused output avoid application side effects. Only the chosen candidate's own or fictional resume is allowed. Basic PII redaction is not comprehensive.
- External integrations need your private credentials; do not claim live validation until both search tools and real Gemini generation succeed.
