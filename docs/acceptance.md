# Final acceptance checklist

**Do not submit an untested live URL.** Run the offline suite, then use your own private credentials and own or fictional resume. The architecture form is due **2 Jan 2027**: https://forms.gle/6LDgVJLk9NKWiH869. Final deadline **3 Jan 2027 23:59:59 IST**: https://forms.gle/qhPwLFgRcu87NuwNA.

## Local quality gates (automated suite passed)
- [x] New sessions have no fictional jobs until explicitly requested.
- [x] PDF/DOCX extraction and consent; invalid upload failure.
- [x] Independent session access isolation, conversation storage, feedback and delete.
- [x] Curated source retrieval and follow-up context; unknown query abstention.
- [x] Mocked Gemini structured claims, entailment failure, usage and sentiment.
- [x] Mocked keyword and resume search, allowed tool names, invalid URL/dedup handling.
- [x] Synthetic what-if keeps baseline and sample constant; commit/discard.
- [x] No real post_job action or dummy live jobs.
- [x] Frontend JavaScript syntax and static HTML ID references.
- [ ] Launch real browser: desktop + mobile widths, check all UI interactions.

## Live provider gates (pending)
- [ ] Configure own MCP URL in environment, own Gemini key or contest credits, pricing rates for chosen model.
- [ ] Ask “What are the Accelerator fees?” verify exact listed facts and source receipt; ask “And what are its timings?” verify context. Ask an unsupported specific price/date outside the KB, verify abstention. A second model may err; inspect responses.
- [ ] Ask “Find AI Engineer jobs.” Real returned titles and original links should be visible; click links and inspect whether they correspond to jobs; no fabricated placeholders.
- [ ] In AI Advisor upload docs/sample_resume.docx after consent. Confirm actual MCP resume search returns jobs with links. Check evidence ledger and ranking. If server uses different input schema or response shape, update adapter and rerun tests. Do not show mock URLs in a video.
- [ ] Open Insights; model input/output tokens, estimated cost and stages must appear for actual model use. Set human feedback, check that it supersedes AI estimate.
- [ ] Close/reopen tab, confirm history in same browser. Use incognito and ensure separate workspace. Test server restart with persistent SQLite storage.
- [ ] Test fictional decision replay separately (₹15k, 2 h/day, no Saturday → ₹25k, 5 h/day and available Saturday). Original baseline remains visible, course rows change, no job re-search.
- [ ] Check alerts, responsive layout and no browser console errors. Run optional browser smoke too.
- [ ] Confirm no secrets in tracked files, git diff, deployment logs, video, screenshots or public links. Review recurring request caps and pricing.
- [ ] Docker build/run or host equivalent. Verify public HTTPS and persistent mounted DB permissions. Test public link from different network; if protected, provide judge test login privately.

## Submit
- [ ] Architecture diagram sent by Jan 2 (eligible participants receive API credits).
- [ ] Own GitHub repository with README and clean commit history; comply with solo participation rules and disclose assistance if required. Learn the code and be ready to defend choices.
- [ ] Deployed HTTPS app URL verified with live providers and accessible to the judges.
- [ ] 2–3 minute video recorded in your voice and checked for credentials/PII.
- [ ] Three final deliverables sent before Jan 3 deadline.
