# Reference audit (11 November 2026)

Every arXiv reference in the paper was checked for a published version. Two sources were used:

- **arXiv record** of each paper (`arxiv.xml` in this folder): the "comment" and "journal reference" fields that authors fill in.
- **Semantic Scholar** batch lookup by arXiv ID (`s2.json` in this folder): venue, pages and DOI.

DBLP refused scripted queries (HTTP 429), so it was not used. Entries marked "one source" should be confirmed on the publisher's page before submission.

## Now cited as published (9)

| Key | Paper | Venue used in the paper | Evidence |
|---|---|---|---|
| hines | Spotlighting | CAMLIS 2024 | Semantic Scholar venue "CAMLIS" (one source) |
| chen_detect | Can IPI attacks be detected and removed? | ACL 2025, pp. 18189–18206 | arXiv comment "ACL 2025 Main" + Semantic Scholar pages |
| camel | Defeating Prompt Injections by Design | IEEE SaTML 2026, pp. 587–618 | Semantic Scholar, DOI 10.1109/SaTML68715.2026.00040 (one source) |
| kholkar | CAPTURE | LLMSEC workshop at ACL 2025 | arXiv comment "Accepted in ACL LLMSec Workshop 2025" (one source) |
| ji | Detection method for prompt injection | KSEM 2025 workshops, pp. 66–73 | arXiv comment "Accepted by KSEM2025 AI & Sec Workshop" + Semantic Scholar pages |
| causalarmor | CausalArmor | ICML 2026 | arXiv journal-reference field (one source) |
| ipiguard | IPIGuard | EMNLP 2025, pp. 1023–1039 | arXiv comment "EMNLP 2025" + Semantic Scholar pages |
| melon | MELON | ICML 2025 (42nd) | arXiv comment "ICML 2025" + the paper's own PDF header |
| taskshield | The Task Shield | ACL 2025, pp. 29680–29697 | Semantic Scholar venue and pages (one source) |
| tracesafe | TraceSafe | COLM 2026 | arXiv comment "Accepted to Conference on Language Modeling (COLM) 2026" (one source) |

(Ten rows: TraceSafe was accepted at COLM, not ICML as the reviewer guessed.)

## Still arXiv only (14)

wallace (2404.13208), progent (2504.11703), brittle (2604.03870), netinject (2607.10490), rall (2510.09093), rashidi (2605.30686), dziemian (2603.15714), livepi (2605.17986), agentred (2606.02240), firewalls (2510.05244), secalign (2507.02735), reasalign (2601.10173), icon (2602.20708), argus (2605.03378).

Neither source lists a venue for these. Most are from 2026 and may be under review. Check again just before submission.

## Other corrections

- **Titles are now verbatim.** The earlier draft had changed "Defense" to "Defence" and "Prioritize" to "Prioritise" inside cited titles (AgentDojo, IPIGuard, MELON, ICON, AgentRedBench, the instruction hierarchy). A cited title is a quotation, so the published spelling is restored. The body of the paper stays in British spelling.
- **Meta SecAlign**: the title on arXiv is now "Meta-SecAlign: Training LLMs against Prompt Injection for Robust Agents" (version 4). Updated.
- **Rall et al.**: all four authors are now listed (Rall, Bauer, Mittal, Fraunholz).
- **Dziemian et al.**: 31 authors; cited as "M. Dziemian *et al.*", which IEEE style allows for more than six authors.
- **McNemar** is no longer cited, because the paper no longer uses that test. **Efron (1979)** is added for the bootstrap and **Fleiss (1971)** for the agreement statistic.
- Author lists of all 24 arXiv references were compared with the arXiv records; no other differences were found.

## About reference [35] (TraceSafe) and the reviewer's objection

The reviewer said TraceSafe does not compare size with architecture, only that accuracy does not scale monotonically with size. **The reviewer is right about the current version** (checked 16 Nov 2026 on arxiv.org/abs/2604.07223):

- arXiv v1 (8 Apr 2026), and the abstract on the ICML 2026 workshop page (poster, "The Second Workshop on Agents in the Wild"), list finding 2 as "Architecture over Scale". Our first audit quoted this wording.
- arXiv v2 (9 Aug 2026), comment "Accepted to Conference on Language Modeling (COLM) 2026", renames finding 2 "Scale Is Not the Deciding Factor": "Trajectory detection accuracy does not scale monotonically with model size", and general-purpose LLMs outperform specialised guardrails. No comparison of architecture with size.

We cite the COLM version, so our Limitations sentence now says only what v2 says: guardrail models' accuracy at detecting risks in tool-calling traces does not rise steadily with model size, which is a different question from an agent's own resistance.
