# 2:40 demonstration outline (Shivasri)

Only record after the live acceptance checklist passes. Demonstrate only features that actually work. Avoid opening environment files or showing personal account details. Use the synthetic resume provided or your own.

**0:00–0:18 | Customer problem.** 
“Hi, I'm Shivasri. I built NextMove as a decision agent for Alumnx. Applicants don't merely need course information or a list of jobs. They need to know which path is supported by their skills, constraints and current opportunities.”

**0:18–0:42 | Grounded conversational agent.**
AI Advisor: ask about fees and follow up on timings. Open evidence receipts and query stages. Ask an unsupported question and show the honest abstention. Point out saved conversations.

**0:42–1:17 | Live jobs and evidence.**
Search AI Engineer jobs through chat. Upload the fictional developer resume with consent. Show live, returned links and one requirement ledger with candidate evidence versus missing skills. “I separate contextual resume claims, listed skills and missing evidence. The coverage figure is not a hiring probability.”

**1:17–1:55 | Signature what-if.**
Load the explicitly labeled synthetic walkthrough (explain these are not vacancies). Show ₹15,000 and two hours/day, no Saturday availability: both course options are outside budget and other constraints remain. Replay ₹25,000, five hours/day and Saturday availability. Show exactly which rows change, compare paths, and do NOT commit. “The replay uses the same job snapshot with no extra model or portal call; changing an input does not silently alter my actual profile.”

**1:55–2:18 | Observability and cost.**
Show Insights: actual token and estimated cost stage totals, human feedback vs inferred AI sentiment, sampled role requirements and unresolved questions. Evaluation Lab: 32 curated source checks and 19 deterministic checks. Say these are offline tests, not measured accuracy on real candidates.

**2:18–2:40 | Engineering.**
Show architecture: Python request router, source retrieval/claim checks, read-only MCP, deterministic decisions and SQLite. “The compact catalog didn't need an embedding service; calculations are deterministic. Secrets stay server-side, and raw resume files aren't retained. The goal is a transparent decision we can verify.”

Do not claim employment outcomes, official Alumnx endorsement or customer adoption. Record your own explanation after learning and testing the system.
