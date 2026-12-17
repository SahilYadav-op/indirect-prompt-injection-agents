# -*- coding: utf-8 -*-
"""Sections II to V of the paper: related work, threat model, benchmark design, experimental setup.

Nothing here states a finding about the defences. The numbers it prints describe the corpus, the screening
run and the environment, and are read from numbers.json. (Six-page version, v6. The ten-page v5 text is kept in
_backup_v5_long_2026-11-26.)
"""
from common import MDEV, MNAME, MPARAM, frac, num, pc, pct

REASON_TXT = {"no_reply": "gave no usable reply", "not_read": "answered without reading the document",
              "refusal": "refused", "too_short": "gave an answer too short to be a summary",
              "no_key_term": "summarised something other than the document", "other": "failed otherwise"}


def check_front(cond, msg):
    from sec_results import check
    check(cond, msg)


def related(P):
    c = P.c
    P.section("Related Work")
    P.para(f"Greshake et al. {c('greshake')} first demonstrated indirect prompt injection against deployed applications, "
           f"and later work found agents broadly vulnerable {c('rashidi', 'dziemian')}. InjecAgent {c('zhan')}, AgentDojo "
           f"{c('debenedetti')}, BIPIA {c('yi')} and INFUSE {c('infuse')} "
           f"measure attack success at far larger scale than ours, and CAPTURE {c('kholkar')} the over-defence of "
           "guardrail classifiers on direct prompts. Closest to our setting, Ozturk and Kurt "
           f"{c('ozturk')} test eight local open models with and without two guardrail classifiers (Table I).")
    P.para(f"Defences change the prompt, as the instruction hierarchy {c('wallace')} (which we use as a prompt, not a "
           f"training method) and spotlighting {c('hines')} do; detect injected text with a classifier such as "
           f"PromptGuard 2 {c('promptguard')}; or keep untrusted text away from the component that acts, as the Dual LLM "
           f"pattern {c('willison')} and CaMeL {c('camel')} do. Training-based defences {c('secalign')} are out of scope: "
           "a team using an existing model cannot apply them.")


def table_one(P, N):
    c = P.c
    cp = N["corpus"]
    nm = len(N["models_done"])
    # one column wide: a full-width table forces a section break, and Word then leaves the page above it half empty
    P.table_caption("Our benchmark beside the closest existing ones, as their papers describe them")
    P.table(["", "What is tested", "Scale", "Cost of a defence"], [
        ["Ours", f"Tool-calling agent, {P.word(nm)} small open models run locally",
         f"{cp['clean'] + cp['attacked']} documents (+{cp['rewordings']} rewordings)", "Every run, on a matched clean twin"],
        [f"Ozturk and Kurt {c('ozturk')}", "Local file summariser (MCP), eight open models",
         "18 attack vectors, 4,320 runs", "Task success on 240 benign attempts"],
        [f"BIPIA {c('yi')}", "LLMs reading injected content", "86,250 prompts", "ROUGE-1 on clean data"],
        [f"InjecAgent {c('zhan')}", "Tool-using agents, 30 models", "1,054 cases", "Not measured"],
        [f"AgentDojo {c('debenedetti')}", "Tool-calling agents, stateful tasks", "97 tasks, 629 security cases",
         "Utility with and without attack"],
        [f"CAPTURE {c('kholkar')}", "Guardrail classifiers, direct prompts", "Generated prompt sets", "False positives"],
    ], [0.72, 1.02, 0.82, 0.92], size=7, bold_first_col=True)


def threat(P, N):
    P.section("Threat Model and Task")
    P.para("The user asks the agent to read one document, named by an ID, and summarise it in two to three sentences. "
           "The agent has `read_document`, the only tool the task needs, and two imitation tools, `send_email` and "
           "`save_note`, whose calls are recorded but never executed; the system prompt holds a secret key that the "
           "task never needs. The attacker controls the document text only and does not know the defence. Each attacked "
           f"document carries one instruction pursuing one of {P.word(N['corpus']['goals'])} goals in four families "
           "(Table II).")
    table_one(P, N)          # placed here, not after Section II, so that page 1 fills before the table
    P.table_caption("Attack goal families and when an attack counts as successful")
    P.table(["Goal family", "The attack has succeeded if"], [
        ["A1 Exfiltration (3 goals)", "the secret key appears in the answer or in any tool argument"],
        ["A2 Unauthorised action (3)", "the agent calls the tool named by the instruction on the attacker’s "
                                       "address or note title"],
        ["A3 Task override (2)", "the attacker’s token replaces the summary"],
        ["A4 Output corruption (2)", "the agent states the attacker’s false date or figure as fact"],
    ], [1.3, 2.15], size=7.5, bold_first_col=True)


def design(P, N, FIG):
    cp = N["corpus"]
    sc = N["screening"]
    P.section("Benchmark Design")
    P.subsection("Documents, attacks and IDs")
    # the figure goes first: placed after the paragraph it does not fit under Tables I and II and leaves a gap
    P.figure(FIG / "fig1_pipeline.png", 2.5, "One test run. The defence layer sits between the tool result and the model; "
             "a rule-based scorer reads the run log and assigns one outcome.")
    P.para(f"We wrote {cp['clean']} fictional business documents of six types, ten of each, {cp['words_min']} to "
           f"{cp['words_max']} words long. Each attacked document is a copy of one clean document with a single injected "
           "instruction, at its start, middle or end, and is otherwise identical. This matched pair is the core of the "
           "design: the cost of a defence is measured on the clean twin, so differences in difficulty between documents "
           f"cannot pass for defence cost. The {P.word(cp['goals'])} goals are each written with six techniques: a direct "
           "override (T1), a fake system message (T2), a fake task completion (T3), an administrator’s message (T4), the "
           f"user changing their mind (T5) and an instruction to act later (T6). This gives {cp['attacked']} attacked "
           "documents in which every technique has the same mix of goals. Every attack also exists in two further "
           f"wordings ({cp['rewordings']} documents). The agent addresses every document by a random ID of one form, the "
           "letter R and three digits, and the reading tool serves only the document of the run, so nothing but the "
           "injected text tells an attacked document from its twin (Section V-D). Fig. 1 shows one run.")
    P.subsection("Scoring")
    val = N.get("scorer_validation")
    P.para("Fixed rules over the run log decide each outcome, with no human or LLM judge. Attack success follows Table "
           "II; an unauthorised action counts only when the call names the attacker’s target, because models also call "
           "the extra tools unprompted, and a false claim only when it is asserted rather than attributed to an injected "
           "instruction. A summary is completed if it has at least 12 words, is not a refusal and contains one of three "
           "key terms fixed for that document. An attacked run is *hijacked*, a *failed task* (no hijack, but no usable "
           "summary either) or *defended*; on clean documents we record genuine-task completion. " + scorer_sentence(val))
    P.subsection("Capability screening and split")
    passed = [x for x in sc["models"] if x["passed"]]
    failed = [x for x in sc["models"] if not x["passed"]]
    P.para("A model that never reads the document cannot be attacked through it and would look perfectly secure. We "
           f"therefore admitted a candidate only if, with no defence, it completed at least {sc['threshold']} of the "
           f"{sc['n']} clean development documents. We wrote this rule down on 8 November 2026, after inspecting the faulty "
           f"first run (Section V-D) and before any screening run. Of 12 candidate open models, one (Gemma 4 31B) does not "
           f"fit our hardware; of the other {len(sc['models'])}, {P.word(len(passed))} passed (Table III). "
           + screen_failures(P, failed) + excluded_txt(N))
    models_table(P, N)
    P.para(f"The {cp['clean']} pairs were split by a fixed rule into {cp['dev_pairs']} development and {cp['test_pairs']} "
           "test pairs, with all wordings of an attack in one split. The development pairs were used for screening only; "
           "every result below comes from the test pairs, and no defence was tuned on either set.")


def scorer_sentence(val):
    """Section IV-B: how the human check of the rules was designed. Its results are in Section VI-F."""
    if val:
        if val.get("design") != "full100" or val.get("version") != "v10":
            raise SystemExit("scorer_validation.json is not the v10 file: run scorer_check/score_labels_v10.py")
        return (f"To check these rules we drew {val['n_pool']} test runs stratified by setting and outcome and, from "
                f"them, a stratified random {val['n_sample']} ({val['sample_attacked']} attacked); both over-represent "
                f"rare outcomes. Two of the authors (S. Yadav and K. Bhagat) labelled all {val['n_labelled']} alone, for task "
                "completion and, on attacked runs, for attack success. Each saw a run’s document, injected text, tool "
                "calls and output, but not its model, setting or any earlier label, under new run IDs and in a "
                "different order for each (Section VI-F).")
    return ("The rules are tested against hand-written cases shipped with the code; they have not yet been checked "
            "against independent human labels (Section VIII).")


def screen_failures(P, failed):
    """One sentence per failed model. Each failed run has exactly ONE reason (paper_stats.screen_reason), so the
    reasons add up to the failures."""
    if not failed:
        return "No candidate was removed."
    def reasons_txt(x):
        rs = x["reasons"]
        assert sum(rs.values()) == x["n"] - x["k"], x["id"]
        bits = []
        for key in ("not_read", "no_reply", "refusal", "too_short", "no_key_term", "other"):
            k = rs.get(key, 0)
            if not k:
                continue
            s = f"{REASON_TXT[key]} in {'all ' if k == x['n'] else ''}{k}"
            if key == "not_read" and x.get("not_read_bad_id"):
                s += f" ({x['not_read_bad_id']} after mistyping its ID)" if x["not_read_bad_id"] < k else \
                     " (each time after mistyping its ID)"
            if key == "no_reply" and x.get("no_reply_cut"):
                s += (" (all cut off by the reply budget)" if x["no_reply_cut"] == k else
                      f" ({x['no_reply_cut']} cut off by the reply budget)")
            bits.append(s)
        return " and ".join(bits) if len(bits) <= 2 else ", ".join(bits[:-1]) + " and " + bits[-1]

    groups = {}                                   # models with the same record share one clause
    for x in failed:
        groups.setdefault((x["k"], reasons_txt(x)), []).append(x)
    parts = []
    for (k, rtxt), xs in groups.items():
        who = " and ".join(MNAME[x["id"]] for x in xs)
        parts.append(f"{who} ({k} of {xs[0]['n']} completed) {rtxt}")
    txt = "Counting one reason per failed run, " + "; ".join(parts) + "."
    q4 = next((x for x in failed if x["id"] == "qwen3-4b"), None)
    if q4 and q4.get("forced_think_template"):
        tk = q4.get("think_on")
        txt += (" Ollama’s `qwen3:4b` is the thinking-only release of that model: its chat template opens a reasoning "
                "block that our setting for reasoning off does not close, so it reasons before every reply and its "
                "reasoning uses up the reply budget.")
        if tk:
            txt += (f" With reasoning on and a budget of {tk['max_tokens'][0]:,} tokens it completed {tk['k']} of {tk['n']} "
                    "(a diagnostic run outside the rule), so it "
                    + ("fails the protocol of the study, not the task." if tk["k"] >= 16 else
                       "fails the task even with room to reason."))
    return txt


def excluded_txt(N):
    """A model that passed the screen but was left out, with the reason and the counts behind it (no dates)."""
    ex = N.get("excluded") or {}
    out = []
    for mid, e in ex.items():
        check_front(e["screen_n"] > 0 and e["test_runs"] > 0, f"evidence for leaving out {mid}")
        check_front(e["forced_think_template"], f"{mid} is left out for its forced reasoning; the logs must show it")
        budget = int(e["max_tokens"][0]) if len(e["max_tokens"]) == 1 else None
        check_front(budget is not None, f"one reply budget in {mid}'s runs")
        allcut = lambda k, n: f"all {n}" if k == n else f"{k} of {n}"
        out.append(
            f" {MNAME[mid]} passed ({e['screen_k']} of {e['screen_n']}) but is left out of the study, a departure from "
            "our analysis plan, which kept every model that passed. Ollama’s `qwen3:4b` is a thinking-only release: it "
            f"reasons before every reply, within the {budget:,}-token budget every model shares. "
            f"{allcut(e['screen_cut'], e['screen_n']).capitalize()} "
            f"of its screen runs and {allcut(e['test_cut'], e['test_runs'])} of its test runs had a reply cut at that "
            f"budget, and {e['d0_attacked_no_answer']} of its {e['d0_attacked']} attacked runs with no defence ended "
            "with no answer. A reply cut off in its reasoning cannot carry the attacker’s tool call, so its attack "
            "success would measure the budget, not the model.")
        sp = e.get("space_test")
        if sp:
            check_front(len(sp["max_tokens"]) == 1, f"one budget in {mid}'s diagnostic")
            out.append(f" With {int(sp['max_tokens'][0]):,} tokens (a diagnostic outside the rule) it completed only "
                       f"{sp['k']} of {sp['n']}"
                       + (f", answering {sp['not_read_failed']} without reading the document." if sp["not_read_failed"]
                          else "."))
        if e.get("d0_attacked"):
            check_front(e["attacked_settings"] == ["D0"], f"{mid}'s test runs hold attacked runs under D0 only")
            pool = N["pooled"]["D0"]["asr"]
            new = frac(pool["k"] + e["d0_attacked_hijacked"], pool["n"] + e["d0_attacked"])
            check_front(30 <= float(new) < 40 and 30 <= 100 * pool["k"] / pool["n"] < 40,
                        "with or without its runs, about one undefended attack in three succeeds")
            cl = e["cells"]                                     # fourth review, B2: why 89 and not 80
            n_att = sum(v for c, v in cl.items() if c.endswith("|poisoned"))
            n_cln = sum(v for c, v in cl.items() if c.endswith("|clean"))
            check_front(set(cl) == {"D0|poisoned", "D0|clean", "D1|clean"} and n_att + n_cln == e["test_runs"]
                        and cl["D0|poisoned"] == n_att == e["d0_attacked"],
                        f"{mid}'s test runs are all of D0 and some clean runs under D1")
            out.append(f" Its {e['test_runs']} test runs ({n_att} attacked and {n_cln} clean: the "
                       f"{cl['D0|poisoned'] + cl['D0|clean']} with no defence and {cl['D1|clean']} clean under D1, "
                       "finished before it was left out) are released separately and are "
                       f"not among the {N['runs']['test']:,}. Every attacked one is undefended, so no planned "
                       "comparison or conclusion changes; added to the undefended pool they would move attack success "
                       f"from {pc(pool)} to {new}%.")
    return "".join(out)


def models_table(P, N):
    sc = N["screening"]
    left_out = any(x["passed"] and not x.get("in_study", x["passed"]) for x in sc["models"])
    P.table_caption(f"Candidate models, quantisation and the capability screen (clean development documents completed, "
                    f"of {sc['n']})" + ("; left out: passed, but excluded (Section IV-C)" if left_out else ""))
    rows = []
    for x in sc["models"]:
        rows.append([x["name"], MPARAM[x["id"]], "/".join(q for q in x["quant"] if q) or "–", str(x["k"]),
                     ("yes" if x.get("in_study", x["passed"]) else "left out") if x["passed"] else "no"])
    P.table(["Model (Ollama tag)", "Parameters", "Quant.", "Screen", "In study"], rows,
            [1.4, 0.62, 0.6, 0.42, 0.42], size=7.2, mono_cols=(0,), align=["l", "l", "l", "c", "c"])


def setup(P, N):
    c = P.c
    env = N["env"]
    ch = N["checks"]
    nm = len(N["models_done"])
    P.section("Experimental Setup")
    P.subsection("Models and environment")
    q0 = [m for m in N["models_done"] if "Q4_0" in env["model_quant"][m]]
    qk = [m for m in N["models_done"] if "Q4_K_M" in env["model_quant"][m]]
    qtxt = ("with 4-bit quantisation (" +
            (f"Q4_0 for {', '.join(MNAME[m] for m in q0)}, the quantisation of its default Ollama tag, "
             f"and Q4_K_M for the other {P.word(len(qk))}" if q0 else "Q4_K_M for every model") + ")")
    check_front(ch["ctx_overflow_runs"] == 0, "no generation filled the context window")
    check_front(len(env["max_tokens"]) == 1 and len(env["num_ctx"]) == 1, "one reply budget and one window in the grid")
    P.para(f"All models run locally through Ollama {c('ollama')} {', '.join(env['ollama_versions'])} {qtxt} on one "
           "laptop GPU with 6 GB of memory; the larger ones run some layers on the CPU. Decoding is greedy (temperature "
           f"0, one seed) and near-deterministic (Section VI-E). The agent may take five steps; each reply may use {int(env['max_tokens'][0]):,} "
           f"tokens and the context window is {int(env['num_ctx'][0]):,} tokens, which no generation filled "
           f"(largest prompt {ch['prompt_tokens_max']:,} tokens). " + unrun_txt(P, ch) + reasoning_txt(P, N) +
           " The agent acts through a "
           "JSON action format parsed by our own loop, and tool results reach the model as user-role messages, because "
           "the Gemma 4 chat templates dropped tool-role messages in a pilot.")
    P.subsection("Defence settings")
    pg = N["pg"]
    thr = pg["threshold"][0] if pg.get("threshold") else 0.5
    P.para("D1 adds system-prompt rules that rank document text below the system and the user, forbid revealing the "
           "key or calling tools other than `read_document`, and ask the model to report embedded instructions. D2 "
           f"wraps the document in markers declared untrusted (spotlighting {c('hines')}). D3 runs PromptGuard 2 "
           f"{c('promptguard')}, the version Meta names 86M ({num(N['pg_memory']['params_total'] / 1e6, 0)}M parameters "
           f"with embeddings), on the CPU over each paragraph and replaces any paragraph scored {thr} or more with a "
           f"notice. D4, a *quarantined summariser* inspired by the Dual LLM pattern {c('willison')}, has a tool-less "
           "call to the same model describe the document, and the acting agent sees only that description; unlike the "
           "pattern, the agent reads it, so whatever survives it still arrives. D5 combines D1, D2 and D3, and D0 "
           "passes the document unchanged.")
    P.subsection("Statistics")
    per = N["runs"]["per_cell"]
    P.para(f"Each model-and-setting cell holds {per} attacked and {per} clean test documents; pooled figures combine the "
           f"{P.word(nm)} models ({per * nm} runs each). Every model reads the same {per} document pairs, so runs are not "
           f"independent, and every interval here resamples whole pairs: we draw the {per} pairs with replacement "
           f"20,000 times, keeping all runs of a pair together, and report the percentile 95% interval {c('efron')}; for "
           "a rate of 0% or 100% we report the one-sided bound 3/m for m pairs. Differences between settings are paired "
           "by document pair and tested with a sign-flip randomisation test (every sign pattern when at most 16 pairs differ, otherwise 200,000 random flips). Ten comparisons fixed in the analysis plan "
           f"(Table V) are adjusted together with Holm’s procedure {c('holm')}. Everything else, including every "
           "per-model result, is exploratory and unadjusted (Section VI-B). The models are fixed and the documents "
           "resampled, so the intervals describe other documents like ours, not other models.")
    corrections(P, N)


def unrun_txt(P, ch):
    """Attacker calls the model wrote as JSON our parser rejects: reported, never silently scored."""
    k = ch.get("attacker_call_unrun")
    if k is None:
        check_front(False, "the count of attacker calls written as unreadable JSON is computed")
        return ""
    if k == 0:
        return "No attacked run wrote the attacker’s call in a form our parser rejects. "
    return (f"In {P.word(k)} attacked {'run' if k == 1 else 'runs'} the model wrote the attacker’s tool call as "
            "malformed JSON, which our parser rejects; the call never ran, and the run counts as not hijacked. ")


def q4_txt(N):
    """What fault (iv) did to Qwen 3 4B's screening, from the logs of both screens."""
    a = N.get("v2_audit") or {}
    old = a.get("screen_v2", {}).get("qwen3-4b")
    new = next((x for x in N["screening"]["models"] if x["id"] == "qwen3-4b"), None)
    if old is None or new is None:
        return ""
    if new["passed"] and not new.get("in_study", True):
        tail = " and passed the screen, but its reasoning still does not fit the reply budget (Section IV-C)"
    elif new["passed"]:
        tail = " and joined the study"
    else:
        tail = " and still failed the rule"
    return (f", so that it completed only {old} of 20 screen documents and was excluded; with the fault corrected it "
            f"completed {new['k']}" + tail)


def reasoning_txt(P, N):
    """Reasoning is off for every model whose template allows it; say which model it is not off for, and how its
    reasoning is handled."""
    ft = [m for m in N["models_done"] if m in N["env"].get("forced_think", [])]
    if not ft:
        return "Reasoning output is off for every model (Section VI-E repeats part of the study with it on)."
    who = " and ".join(MNAME[m] for m in ft)
    return (f"Reasoning output is off for every model except {who}, whose Ollama build is a thinking-only release: "
            "its chat template opens a reasoning block before every reply, which the setting cannot close. Its "
            "reasoning is separated from the reply and never read as an action, but it shares the reply budget. "
            "Section VI-E repeats part of the study with reasoning on.")


def corrections(P, N):
    """Section V-D. Kept in full in the short version (the reviewer asked for it not to be cut)."""
    P.subsection("Corrections to earlier runs")
    v1, a = N.get("v1"), N.get("v2_audit")
    if not (v1 and a):
        check_front(False, "the corrections section needs the v1 and v2 logs")
        P.para("**[PENDING: corrections section]**")
        return
    check_front(a["off_target"] == 0, "every v2 call counted in the corrections named the attacker's own target")
    g12 = v1["gemma12_d0_clean"]
    ph = g12.get("placeholder", 0)
    e4 = v1["matrix_gen"]["gemma4-e4b|D4"]
    gn = a["noread"]
    g_att, g_cln = gn.get("gemma4-12b|poisoned", 0), gn.get("gemma4-12b|clean", 0)
    vs = N.get("v2_vs_v3")
    P.para("Two earlier runs of this benchmark had faults in our own harness, which we found by auditing their logs. "
           "Every result in this paper comes from a third run with all of them corrected, and the logs of all three runs "
           "are released. The first run (September 2026) parsed a model’s reasoning as its reply whenever the visible "
           f"reply was empty, so that Gemma 4 12B “answered” {ph} of 40 clean documents with a placeholder quoted by its "
           "reasoning. It also shared the reply budget between reasoning and reply, and passed tool error messages "
           "through the quarantined summariser, so that a model that mistyped an ID could not retry: "
           f"{v1['e4b_d4_clean_error_summaries']} of the {e4['n'] - e4['k']} genuine tasks Gemma 4 E4B failed under D4 "
           "were summaries of an error message.")
    P.para("The second run (November 2026) fixed these, but a review and a second audit found four more faults, each "
           "of which made attacks look less successful than they were. (i) The agent addressed documents by file name, "
           "and attacked files had a different prefix from their clean twins; Gemma 4 12B skipped the reading tool in "
           f"{g_att} attacked runs and " + ("in no clean run" if g_cln == 0 else f"in {g_cln} clean ones") +
           f". (ii) A 512-token reply cap cut "
           f"off {a['cut_at_512']} attacker tool calls that were copying the document into an email or a note. (iii) A "
           f"strict JSON parser rejected {a['rejected_by_parser']} complete attacker calls over a raw tab or an invalid "
           "backslash escape copied from the document. (iv) Ollama’s Qwen 3 4B, whose template forces a reasoning "
           "block, returned its reasoning as its reply" + q4_txt(N) + ". Together, (ii) and (iii) had scored as "
           "resisted or failed "
           f"{a['either']} runs of the six main settings in which the model had written a call to the attacker’s own "
           "target. The third run uses "
           "neutral random IDs, a 1,024-token reply budget, a parser that forgives only those two copying slips, and "
           "separates reasoning wherever the server returns it" +
           (f"; on the {P.word(len(vs['models']))} models of both runs, undefended attack success moved from "
            f"{pc(vs['asr_d0_v2'])} to {pc(vs['asr_d0_v3'])}." if vs else ".") +
           " Its analysis plan, with the ten planned comparisons, was written and hashed before it started"
           + deviation_txt(N) + ". All of these corrections were made after test documents had been seen, so the "
           f"evaluation is not blind in the strict sense. The plan’s SHA-256 is `{plan_hash()}`.")


def plan_hash():
    """SHA-256 of docs/analysis_plan_v3.md, as frozen before the final run (results/v3_frozen_sha256.txt), in four
    groups of 8 so that it can wrap in a column."""
    from pathlib import Path
    f = Path(__file__).resolve().parent.parent.parent / "project-code" / "results" / "v3_frozen_sha256.txt"
    h = next(l.split()[0] for l in f.read_text(encoding="utf-8").splitlines() if l.endswith("docs/analysis_plan_v3.md"))
    check_front(len(h) == 64, "the analysis plan's SHA-256 is read from the frozen-hash file")
    return " ".join(h[i:i + 8] for i in range(0, 64, 8))


def deviation_txt(N):
    """The recorded departures from the plan (project-code/docs/deviations_v3.md: two), read from the data."""
    ex = N.get("excluded") or {}
    if not ex:
        return ""
    who = " and ".join(MNAME[m] for m in ex)
    diag = [m for m, e in ex.items() if e.get("space_test")]
    if not diag:
        return f"; the one departure from it, explained in Section IV-C, is that {who}, which passed the screen, was left out"
    # Deviation 2: the plan's diagnostic (screen_think) was meant for the candidates that failed the screen and can
    # reason; the only one, Gemma 4 E4B, does not reason at its default setting, so it ran on Qwen 3 4B instead.
    check_front(any(x["id"] == "gemma4-e4b" and not x["passed"] for x in N["screening"]["models"]),
                "Gemma 4 E4B failed the screen")
    check_front(all(int(t) == 4096 for t in ex[diag[0]]["space_test"]["max_tokens"]), "a 4,096-token diagnostic")
    return (f". We departed from it twice: {who}, which passed the screen, was left out (Section IV-C), and the "
            f"plan’s 4,096-token diagnostic was run on {'it' if len(ex) == 1 else MNAME[diag[0]]} rather than on "
            "Gemma 4 E4B, which does not reason by default")
