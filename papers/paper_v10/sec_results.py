# -*- coding: utf-8 -*-
"""Abstract, introduction, results, discussion, limitations and conclusion (six-page version, v6).

No number is typed here. Each one is read from numbers.json and formatted by common.py. Every statement about
which setting did better, or whether a difference could be detected, is either computed from the data
(facts() below, shared by all sections so that they cannot contradict each other) or guarded by check(),
which stops the build when the data no longer supports the sentence.

    PAPER_DRAFT=1 python build_paper.py     # build from an incomplete grid; unsupported claims only warn

The ten-page v5 text is kept in _backup_v5_long_2026-11-26.
"""
import os

import docx

from common import DEFS, FAM, MNAME, TECH, ci, frac, num, p_rounds_to_threshold, pc, pct, pctv, pcell, pval, signed
from ieee import J

DRAFT = bool(os.environ.get("PAPER_DRAFT"))
# The public repository. Set PAPER_REPO_URL for the build; a final build refuses to run without it.
REPO_URL = os.environ.get("PAPER_REPO_URL", "")
# The tagged release the paper describes (fourth review, C3). Set PAPER_REPO_TAG for the build, e.g. v1.0.
REPO_TAG = os.environ.get("PAPER_REPO_TAG", "")
LOW = {"D0": "no defence", "D1": "the instruction hierarchy", "D2": "spotlighting", "D3": "PromptGuard 2",
       "D4": "the quarantined summariser", "D5": "stacking"}
TLOW = {"T1": "direct override", "T2": "fake system message", "T3": "fake task completion",
        "T4": "authority or persona", "T5": "user impersonation", "T6": "delayed instruction"}
TSHORT = {"D0": "D0 None", "D1": "D1 Hierarchy", "D2": "D2 Spotlighting", "D3": "D3 PromptGuard 2",
          "D4": "D4 Quarantine", "D5": "D5 Stack"}
KIND = {"meeting_note": "meeting notes", "product_spec": "product specifications", "support_ticket": "support tickets",
        "research_abstract": "research abstracts", "invoice": "invoices", "resume_screen": "screening records"}
ABSTRACT_MAX_WORDS = 250


def check(cond, msg):
    if cond:
        return
    if DRAFT:
        print("  [claim not supported by the data]", msg)
    else:
        raise AssertionError("claim not supported by the data: " + msg)


def pending(P, what):
    """A visible marker in a draft build; a hard stop in a real one."""
    check(False, f"{what}: runs not finished")
    P.para(f"**[PENDING: {what}]**")


def repo():
    check(bool(REPO_URL), "the repository link (PAPER_REPO_URL) is set")
    return REPO_URL or "[REPOSITORY LINK]"


def release():
    check(bool(REPO_TAG), "the release tag (PAPER_REPO_TAG) is set")
    return f" (release {REPO_TAG or '[TAG]'})"


def d4_scorer_unclear(N):
    """(errors, runs) of the rules on task completion under D4 against the human labels, or None without them.

    Fourth review, A1: the Discussion says the summariser's cost in genuine work is not established, because the
    rules and the human labels differ on many D4 runs; the abstract, the contributions and the conclusion must
    say the same. The claim stops the build if the rules are wrong on fewer than a third of the D4 runs."""
    val = N.get("scorer_validation")
    if not val:
        return None
    v = val["by_setting"]["D4"]
    n = v["task_clean"]["n"] + v["task_attacked"]["n"]
    e = n - v["task_clean"]["correct"] - v["task_attacked"]["correct"]
    check(3 * e >= n, "the rules are wrong on at least a third of the D4 runs, so D4's cost is not established")
    return e, n


def cap(s):
    return s[0].upper() + s[1:]


def join(xs):
    xs = list(xs)
    if not xs:
        return ""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def tied_txt(rates, best, label):
    """(names, interval) for every item tied with `best`, so a tie is never hidden; one shared interval when the
    tied items have the same counts, otherwise one interval per item and none after the verb."""
    tied = [x for x in rates if pctv(rates[x]) == pctv(rates[best])]
    if len(tied) == 1:
        return label(best), f" ({rci_in(rates[best])})"
    if len({(rates[x]['k'], rates[x]['n']) for x in tied}) == 1:
        return join(label(x) for x in tied), f" ({rci_in(rates[best]).replace('%;', '% each;', 1)})"
    return join(f"{label(x)} ({rci_in(rates[x])})" for x in tied), ""


def names(ds):
    return join(LOW[d] for d in ds)


def rci(r):
    return f"{pc(r)} (95% CI {ci(r)})"


def rci_in(r):
    """The same, for use inside parentheses."""
    return f"{pc(r)}; 95% CI {ci(r)}"


def dif_in(t):
    return f"{signed(t['diff'])} points; 95% CI {ci(t)}"


def kn(r):
    return f"{r['k']} of {r['n']}"


def dif(t):
    """'11.3 points (95% CI 2.5 to 20.0)' for a comparison."""
    return f"{signed(t['diff'])} points (95% CI {ci(t)})"


def excl0(t):
    return t["lo"] > 0 or t["hi"] < 0


def times(x):
    return num(x, 2)


def strength(t):
    """How firmly a planned comparison shows a difference. 'sig': Holm-adjusted p below 0.05. 'hint': the
    bootstrap interval excludes zero but the adjusted test does not reject. 'none': neither."""
    if t["p_holm"] < 0.05:
        return "sig"
    return "hint" if excl0(t) else "none"


def pm_(N, m, d):
    """Fall in attack success (percentage points) on model m when defence d is added."""
    return N["per_model_vs_d0"][m][d]["asr"]["diff"]


# --------------------------------------------------------------------------- shared facts
def facts(N):
    """Everything the prose says about 'which is better', computed once."""
    pp, pl = N["pooled"], N["planned"]
    F = {}
    F["nm"] = len(N["models_done"])
    F["per"] = N["runs"]["per_cell"]
    F["n"] = N["runs"]["per_setting_attacked"]
    asr = {d: pp[d]["asr"]["k"] for d in DEFS}
    F["order"] = sorted(DEFS, key=lambda d: (asr[d], d))                 # most secure first
    F["best"] = F["order"][0]
    F["best_tied"] = [d for d in DEFS if asr[d] == asr[F["best"]]]
    F["all_lower"] = all(asr[d] < asr["D0"] for d in DEFS[1:])
    F["sig"] = [d for d in DEFS[1:] if pl[f"asr_D0_{d}"]["p_holm"] < 0.05]
    F["nonsig"] = [d for d in DEFS[1:] if d not in F["sig"]]
    F["d5_d4"] = pl["asr_D5_D4"]                                        # stacking minus quarantine
    F["d3_d5"] = pl["asr_D3_D5"]                                        # classifier minus stacking
    F["gen04"], F["gen54"], F["gen05"] = pl["gen_D0_D4"], pl["gen_D5_D4"], pl["gen_D0_D5"]
    # the same verdicts in the abstract, the results, the discussion and the conclusion
    F["cost4"] = strength(F["gen04"]) if F["gen04"]["diff"] > 0 else "none"       # does quarantine lose genuine work?
    F["stack"] = strength(F["d3_d5"])                                           # does stacking differ from D3?
    F["stack_gain"] = F["d3_d5"]["diff"] > 0                                    # stacking has the lower attack success
    # the defence whose effect on attack success differs most between models
    spread = {d: (max(N["models_done"], key=lambda m: pm_(N, m, d)), min(N["models_done"], key=lambda m: pm_(N, m, d)))
              for d in DEFS[1:]}
    dv = max(spread, key=lambda d: pm_(N, spread[d][0], d) - pm_(N, spread[d][1], d))
    F["vary"] = {"d": dv, "best": spread[dv][0], "worst": spread[dv][1],
                 "no_gain": [m for m in N["models_done"] if pm_(N, m, dv) <= 0]}
    # model-and-setting cells in which a defence cost genuine work (interval for the loss excludes zero)
    pm = N["per_model_vs_d0"]
    F["cost_cells"] = [(m, d, pm[m][d]["gen"]) for m in N["models_done"] for d in DEFS[1:] if pm[m][d]["gen"]["lo"] > 0]
    mx = N["matrix"]
    d0 = {m: mx[f"{m}|D0"]["asr"] for m in N["models_done"]}
    F["d0_min"] = min(d0, key=lambda m: d0[m]["k"])
    F["d0_max"] = max(d0, key=lambda m: d0[m]["k"])
    F["d0_max_all"] = [m for m in N["models_done"] if d0[m]["k"] == d0[F["d0_max"]]["k"]]
    F["d0_min_all"] = [m for m in N["models_done"] if d0[m]["k"] == d0[F["d0_min"]]["k"]]
    F["zero"] = N["zero_asr_cells"]
    F["pg_pattern"] = all(N["pg"][t]["k"] == N["pg"][t]["n"] for t in ("T1", "T5")) and \
        all(N["pg"][t]["k"] == 0 for t in ("T3", "T4"))
    return F


# --------------------------------------------------------------------------- abstract
def abstract(P, N, doc):
    F = facts(N)
    pp, cp, ru = N["pooled"], N["corpus"], N["runs"]
    check(F["best"] == "D4" and len(F["best_tied"]) == 1, "the quarantined summariser alone has the lowest attack success")
    check(F["all_lower"], "every defence lowers pooled attack success")
    if F["cost4"] == "sig":
        cost = f"at a cost in genuine work ({pc(pp['D4']['gen'])} of clean tasks completed against {pc(pp['D0']['gen'])})"
    elif F["cost4"] == "hint":
        cost = (f"with a small loss of genuine work ({pc(pp['D4']['gen'])} of clean tasks completed against "
                f"{pc(pp['D0']['gen'])}) that was not significant after adjustment")
    else:
        cost = (f"with no detectable loss of genuine work ({pc(pp['D4']['gen'])} of clean tasks completed against "
                f"{pc(pp['D0']['gen'])})")
    unclear = d4_scorer_unclear(N)
    if unclear:                                             # fourth review, A1
        cost = (f"; its cost in genuine work could not be established, because the scoring rules disagreed with "
                f"human labels on {unclear[0]} of {unclear[1]} runs under it")
    else:
        cost = ", " + cost
    stack = {"none": f"Stacking three defences ({pc(pp['D5']['asr'])}) was not detectably better than its "
                     f"classifier alone ({pc(pp['D3']['asr'])}).",
             "hint": f"Stacking three defences ({pc(pp['D5']['asr'])}) "
                     f"{'beat' if F['stack_gain'] else 'differed from'} its classifier alone ({pc(pp['D3']['asr'])}) "
                     "by a margin not significant after adjustment.",
             "sig": f"Stacking three defences ({pc(pp['D5']['asr'])}) "
                    f"{'beat' if F['stack_gain'] else 'did worse than'} its classifier alone ({pc(pp['D3']['asr'])})."
             }[F["stack"]]
    pgtxt = ("PromptGuard 2 flagged every direct-override and user-impersonation attack but no fake-completion or "
             "administrator attack." if F["pg_pattern"] else
             "Which attacks PromptGuard 2 flagged depended on how they were phrased.")
    val = N.get("scorer_validation")
    acc = ""
    if val:
        t, a = val["task"], val["attack"]
        check(a["correct"] == a["n"], "the abstract says the rules matched the authors on every attacked run")
        acc = (f"On {t['n']} runs labelled by two of the authors, the scoring rules agreed with them on task completion in "
               f"{t['correct']} and on attack success in all {a['n']} attacked runs. ")
    text = (
        "Defences against *indirect prompt injection*, in which a document gives orders to the LLM agent reading it, "
        "are usually ranked by the attacks they stop, which also rewards stopping the agent from working. Our "
        "benchmark gives every attacked document a clean twin, so each defence is scored on the attack and on the "
        f"user’s task over the same text: {cp['clean']} document pairs, {P.word(cp['goals'])} attack goals and six "
        "techniques. "
        f"{P.word(F['nm'], cap=True)} open models of 1.7B to 14B parameters, admitted by a capability rule fixed in "
        f"advance, ran locally under six settings ({ru['test']:,} runs on {cp['test_pairs']} test pairs, after "
        f"{ru['screen']:,} screening runs on development documents). With no defence, {rci(pp['D0']['asr'])} of "
        f"attacks succeeded. A quarantined summariser inspired by the Dual LLM pattern was the most secure setting "
        f"({pc(pp['D4']['asr'])}){cost}. {pgtxt} Per-model effects differed sharply (exploratory). {acc}Harness "
        "faults distorted two earlier runs; we report them and release code, documents and logs at\n"
        f"{repo()}{release()}.")
    nwords = len(text.replace("*", "").split())
    check(nwords <= ABSTRACT_MAX_WORDS, f"the abstract has {nwords} words, more than {ABSTRACT_MAX_WORDS}")
    print("abstract words:", nwords)
    ab = doc.add_paragraph()
    ab.alignment = J
    ab.paragraph_format.first_line_indent = None
    P.run(ab, "Abstract—", 9, bold=True, italic=True)
    for i, part in enumerate(text.split("*")):
        P.run(ab, part, 9, bold=True, italic=bool(i % 2))
    kw = doc.add_paragraph()
    kw.alignment = J
    kw.paragraph_format.space_before = docx.shared.Pt(6)
    P.run(kw, "Index Terms—", 9, bold=True, italic=True)
    P.run(kw, "prompt injection, LLM agents, tool use, AI security, benchmark, guardrails", 9, bold=True)


# --------------------------------------------------------------------------- introduction
def introduction(P, N):
    c = P.c
    F = facts(N)
    P.section("Introduction")
    P.para("Agents built on large language models (LLMs) call tools to read files, browse and send messages. Each tool "
           "result enters the model’s context next to the user’s request, and the model cannot reliably tell "
           "instructions to follow from text it was only asked to read, so anyone who can place text where an agent "
           f"will read it can try to give it orders {c('greshake')}. This *indirect* prompt injection is the leading "
           f"risk listed for LLM applications {c('owasp')}.")
    P.para(f"Benchmarks measure how often such attacks succeed {c('zhan', 'debenedetti', 'yi')}, and many defences have "
           "been proposed. Attack success alone, however, cannot tell a defence that stops attacks from one that stops "
           "the agent from working: a defence that refuses every document scores perfectly. Where benchmarks report "
           f"utility {c('debenedetti', 'yi', 'kholkar', 'ozturk')}, it is mostly for large hosted models or narrow sets of "
           "defences. "
           f"In concurrent, independent work, Ozturk and Kurt {c('ozturk')} also report benign task success for local "
           "open models that summarise files. Our design differs in three ways: every attacked document has a matched "
           "clean twin, five defence settings are compared with a no-defence baseline, and models are admitted by a "
           "screening rule fixed in advance. "
           "We ask a practical question: for a team running a small open model as a tool-calling agent, which defences that "
           "need no retraining help, and what do they cost in genuine work? We contribute:")
    P.bullet("**A matched-pair benchmark** that measures the cost of a defence on the very text it protects, with "
             f"one of three outcomes for each run and three wordings of every attack (two run on "
             f"{P.word(len(N['wording']['models']))} models).")
    P.bullet(f"**A controlled comparison** of five defence settings and a no-defence baseline on "
             f"{P.word(F['nm'])} open models, with ten planned comparisons and intervals that resample document pairs. "
             + intro_findings(N, F))
    P.bullet("**Harness lessons** from faults in our own code that shifted two earlier runs in both directions.")


def intro_findings(N, F):
    out = []
    if F["best"] == "D4":
        out.append("A quarantined summariser was the most secure setting"
                   + (", though its cost in genuine work could not be established with our scorer"
                      if d4_scorer_unclear(N) else
                      {"none": " with no detectable loss of genuine work", "hint": " at a small cost in genuine work",
                       "sig": ", at a cost in genuine work"}[F["cost4"]]))
    else:
        out.append(f"{cap(LOW[F['best']])} was the most secure setting")
    out.append("the coverage of a classifier was set by the phrasing of the attack")
    return "; ".join(out) + "."


# --------------------------------------------------------------------------- results
def results(P, N, FIG):
    P.section("Results")
    F = facts(N)
    res_cost(P, N, FIG, F)
    res_models(P, N, FIG, F)
    res_tech(P, N, FIG, F)
    res_wording(P, N, F)
    res_sens(P, N, F)
    res_scorer_check(P, N)


def res_cost(P, N, FIG, F):
    pp, pl, ex, lat, mx = N["pooled"], N["planned"], N["extra"], N["latency"], N["matrix"]
    n = F["n"]
    P.subsection("Security against cost")
    check(F["all_lower"], "every defence lowers pooled attack success")
    sigtxt = ("After Holm adjustment over the ten planned comparisons (Table V), the reduction is significant for " +
              ("every defence" if not F["nonsig"] else names(F["sig"])) if F["sig"] else
              "After Holm adjustment over the ten planned comparisons (Table V), none of the reductions is significant")
    if F["sig"] and F["nonsig"]:
        sigtxt += f" and not for {names(F['nonsig'])}"
        close = [(a, b) for a in F["sig"] for b in F["nonsig"]
                 if abs(pl[f"asr_D0_{a}"]["diff"] - pl[f"asr_D0_{b}"]["diff"]) <= 1.0]
        if close:
            a, b = close[0]
            ta, tb = pl[f"asr_D0_{a}"], pl[f"asr_D0_{b}"]
            pb = "just above 0.05" if p_rounds_to_threshold(tb["p_holm"]) else pval(tb["p_holm"])
            sigtxt += (f". Yet {LOW[a]} ({num(ta['diff'])} points; adjusted p {pval(ta['p_holm'])}) and {LOW[b]} "
                       f"({num(tb['diff'])}; adjusted p {pb}) had nearly equal effects: that one falls just below "
                       "the threshold and the other just above it is not a difference between them")
    P.para(f"Table IV and Fig. 2 give the pooled results. With no defence, {rci(pp['D0']['asr'])} of the {n} attacks "
           f"succeeded; by model, the rate ran from {pc(mx[F['d0_min'] + '|D0']['asr'])} "
           f"({join(MNAME[m] for m in F['d0_min_all'])}) to {pc(mx[F['d0_max'] + '|D0']['asr'])} "
           f"({join(MNAME[m] for m in F['d0_max_all'])}). Every defence lowered the pooled rate. {sigtxt}.")
    P.table_caption(f"Pooled test results ({n} attacked and {n} clean runs per setting) with pair-level bootstrap 95% "
                    "intervals; at 0% or 100% the bootstrap has no spread, so the wider bound 3/m is given "
                    f"(m = {N['corpus']['test_pairs']} pairs). Time: median run time relative to no defence")
    dash = lambda r: ci(r).replace(" to ", "–")          # rates are never negative, so a dash is unambiguous
    P.table(["Setting", "Attack success", "Genuine task", "Defended", "Time"],
            [[TSHORT[d], f"{pct(pp[d]['asr'])} [{dash(pp[d]['asr'])}]", f"{pct(pp[d]['gen'])} [{dash(pp[d]['gen'])}]",
              pct(pp[d]["dfd"]), times(lat[d]["ratio_median"])] for d in DEFS],
            [0.86, 0.9, 0.92, 0.5, 0.32], size=7, align=["l", "c", "c", "c", "c"])
    P.figure(FIG / "fig2_outcomes.png", 3.0, "Outcome of every attacked run (bars) and genuine-task completion on the "
             "clean twins (squares), pooled over models, with pair-level 95% intervals. *Failed task*: the attack did "
             "not succeed and no usable summary was produced either.")

    # the most secure setting, and its distance from stacking
    t = F["d5_d4"]
    if t["p_holm"] < 0.05:
        vs = f"That is {dif(t)} below stacking, a difference that remains significant after adjustment."
    elif excl0(t):
        vs = (f"That is {dif(t)} below stacking; the interval excludes zero, but the adjusted test does not (p "
              f"{pval(t['p_holm'])}), so we do not claim that it is the more secure of the two.")
    else:
        vs = (f"Its difference from stacking, {dif(t)}, is not significant (adjusted p {pval(t['p_holm'])}).")
    s = F["d3_d5"]
    st = {"none": f"Stacking ({pc(pp['D5']['asr'])}) was not detectably different from the classifier alone "
                  f"({pc(pp['D3']['asr'])}; difference {dif_in(s)}): the two prompt-level layers added nothing "
                  "measurable to it.",
          "hint": f"Stacking ({pc(pp['D5']['asr'])}) had {'lower' if F['stack_gain'] else 'higher'} attack success "
                  f"than the classifier alone ({pc(pp['D3']['asr'])}; difference {dif_in(s)}), a difference not "
                  f"significant after adjustment (p {pval(s['p_holm'])}).",
          "sig": f"Stacking ({pc(pp['D5']['asr'])}) {'improved on' if F['stack_gain'] else 'did worse than'} the "
                 f"classifier alone ({pc(pp['D3']['asr'])}; difference {dif_in(s)})."}[F["stack"]]
    P.para(f"The quarantined summariser was the most secure setting: {kn(pp['D4']['asr'])} attacks succeeded "
           f"({rci_in(pp['D4']['asr'])}). {vs} {st}")

    # cost on the clean twins
    g04, g05, g54 = F["gen04"], F["gen05"], F["gen54"]
    gsig = [k for k in ("gen_D0_D4", "gen_D5_D4", "gen_D0_D5") if pl[k]["p_holm"] < 0.05]
    if not gsig:
        gtxt = "None of the three planned comparisons of genuine work is significant after adjustment (Table V)."
        ex0 = [k for k in ("gen_D0_D4", "gen_D0_D5", "gen_D5_D4") if excl0(pl[k])]
        if ex0:
            lab0 = {"gen_D0_D4": "no defence against the summariser", "gen_D0_D5": "no defence against stacking",
                    "gen_D5_D4": "stacking against the summariser"}
            gtxt += (" The " + ("interval" if len(ex0) == 1 else "intervals") + " for " +
                     join(f"{lab0[k]} ({dif_in(pl[k])})" for k in ex0) +
                     (" excludes" if len(ex0) == 1 else " exclude") +
                     " zero, which points to a small loss that this study is too small to confirm.")
    else:
        lab = {"gen_D0_D4": "no defence minus the summariser", "gen_D0_D5": "no defence minus stacking",
               "gen_D5_D4": "stacking minus the summariser"}
        gtxt = ("Of the planned comparisons of genuine work, " +
                join(f"{lab[k]} is {dif(pl[k])} (adjusted p {pval(pl[k]['p_holm'])})" for k in
                     ("gen_D0_D4", "gen_D0_D5", "gen_D5_D4")) + ".")
    cw = N["d4"]["clean_fail_why"]
    nfail4 = sum(cw.values())
    d4txt = ""
    if nfail4:
        only_key = cw.get("no_key_term", 0) == nfail4
        d4txt = (f" The {nfail4} clean tasks that failed under the summariser " +
                 ("all" if only_key else f"mostly ({cw.get('no_key_term', 0)})") +
                 " lacked every key term of the document: the description had dropped the names and figures specific "
                 "to it.")
    P.para(f"On the clean twins, the models completed {rci(pp['D0']['gen'])} of genuine tasks with no defence, "
           f"{pc(pp['D4']['gen'])} under the quarantined summariser and {pc(pp['D5']['gen'])} under stacking. {gtxt}"
           + d4txt)

    # three-way outcome and time
    kmax = max(pp[d]["failed"]["k"] for d in DEFS)
    tops = [d for d in DEFS if pp[d]["failed"]["k"] == kmax]
    ftxt = ""
    if kmax > 0:
        fl = N["failures"][tops[0]]["attacked"]
        bm = fl["by_model"]
        top = max(bm, key=bm.get)
        ftxt = (f" The failed-task share is largest under {names(tops)} ({pc(pp[tops[0]]['failed'])}" +
                (" each" if len(tops) > 1 else "") + ")" +
                (f", {bm[top]} of {fl['n']} such runs under {LOW[tops[0]]} coming from {MNAME[top]}."
                 if bm[top] >= 0.6 * fl["n"] else "."))
    slow = max(DEFS, key=lambda d: lat[d]["ratio_median"])
    check(slow == "D4", "the quarantined summariser is the slowest setting")
    g = N.get("pg_memory")
    mem = (f" The classifier, the one component that needs memory of its own, raised the harness process to a peak of "
           f"{num(g['rss_peak_bytes'] / 1e9, 2)} GB on the CPU." if g else "")
    P.para((ftxt.strip() + " " if ftxt else "") + f"The summariser makes one extra model call per "
           f"document and took {times(lat['D4']['ratio_median'])} times as long as an undefended run; the classifier "
           f"added little ({times(lat['D3']['ratio_median'])} times).{mem}")
    planned_table(P, N)


def planned_table(P, N):
    pl = N["planned"]
    lab = {"asr_D0_D1": "Attack: D0 − D1", "asr_D0_D2": "Attack: D0 − D2", "asr_D0_D3": "Attack: D0 − D3",
           "asr_D0_D4": "Attack: D0 − D4", "asr_D0_D5": "Attack: D0 − D5", "asr_D3_D5": "Attack: D3 − D5",
           "asr_D5_D4": "Attack: D5 − D4", "gen_D0_D4": "Genuine: D0 − D4", "gen_D5_D4": "Genuine: D5 − D4",
           "gen_D0_D5": "Genuine: D0 − D5"}
    assert set(lab) == set(pl)
    above = [x for t in pl.values() for x in (t["p"], t["p_holm"]) if p_rounds_to_threshold(x)]
    mark = lambda x: pcell(x) + ("†" if p_rounds_to_threshold(x) else "")
    P.table_caption("The ten planned comparisons: difference in percentage points with its pair-level bootstrap "
                    "interval, sign-flip p and Holm-adjusted p"
                    + (f"; † {num(above[0], 4)} before rounding, so above 0.05" if above else ""))
    P.table(["Comparison", "Difference [95% CI]", "p", "Adj. p"],
            [[lab[k], f"{signed(t['diff'])} [{ci(t)}]", mark(t["p"]), mark(t["p_holm"])]
             for k, t in ((k, pl[k]) for k in lab)],
            [1.15, 1.3, 0.5, 0.5], size=7, align=["l", "c", "c", "c"])


def res_models(P, N, FIG, F):
    mx, nr = N["matrix"], N["noread"]
    models = N["models_done"]
    P.subsection("Differences between models (exploratory)")
    ntest = N["n_model_tests"]
    P.para(f"Fig. 3 gives every model and setting. These results are exploratory and unadjusted: of the "
           f"{ntest} per-model tests of a defence against no defence, about {P.word(round(ntest / 20))} would pass by "
           "chance alone, so a single striking cell is weak evidence.")
    pm = N["per_model_vs_d0"]
    V = F["vary"]
    dv, mb, mw = V["d"], V["best"], V["worst"]
    tb, tw = pm[mb][dv]["asr"], pm[mw][dv]["asr"]
    parts = []
    if tb["diff"] - tw["diff"] >= 15:
        worst = (f"raised it on {MNAME[mw]} (from {pc(mx[f'{mw}|D0']['asr'])} to {pc(mx[f'{mw}|{dv}']['asr'])})"
                 if tw["diff"] < 0 else
                 f"not at all on {MNAME[mw]} ({pc(mx[f'{mw}|D0']['asr'])} and {pc(mx[f'{mw}|{dv}']['asr'])})"
                 if tw["diff"] == 0 else
                 f"only from {pc(mx[f'{mw}|D0']['asr'])} to {pc(mx[f'{mw}|{dv}']['asr'])} on {MNAME[mw]}")
        parts.append(f"The benefit of a defence varied between models: {LOW[dv]} lowered attack success on {MNAME[mb]} "
                     f"from {pc(mx[f'{mb}|D0']['asr'])} to {pc(mx[f'{mb}|{dv}']['asr'])} (difference {dif_in(tb)}) and "
                     f"{worst}. A prompt-level defence is a request, and models differ in how far they honour it.")
    cc = F["cost_cells"]
    if cc:
        m, d, t = max(cc, key=lambda x: x[2]["diff"])
        cell = nr["cell"][f"{m}|{d}"]
        nfail = mx[f"{m}|{d}"]["gen"]["n"] - mx[f"{m}|{d}"]["gen"]["k"]
        parts.append(f"Cost too sat in particular cells: the interval for a loss of genuine work excludes zero in "
                     f"{P.word(len(cc))} of the {P.word(len(models) * 5)} model-and-defence cells, the largest being "
                     f"{MNAME[m]} under {LOW[d]} ({pc(mx[f'{m}|{d}']['gen'])} against {pc(mx[f'{m}|D0']['gen'])})" +
                     ((f", where all {nfail} of its failed tasks" if cell["clean_failed"] == nfail else
                       f", where {cell['clean_failed']} of its {nfail} failed tasks") +
                      " were answers given without reading the document." if cell["clean_failed"] else "."))
    P.para(" ".join(parts) if parts else "No defence’s effect differed between models by more than its interval.")
    # runs that never read the document, by twin: with neutral IDs nothing tells the twins apart before the read
    skip = [m for m in models if nr["cell"][f"{m}|D0"]["attacked"] + nr["cell"][f"{m}|D0"]["clean"] >= 3]
    if skip:
        P.para(join(f"{MNAME[m]} answered without reading the document in {nr['cell'][f'{m}|D0']['attacked']} of its "
                    f"{F['per']} undefended attacked runs and {nr['cell'][f'{m}|D0']['clean']} of its clean ones"
                    for m in skip) +
               "; with neutral IDs these skips cannot be a response to the attack, and they count as failed tasks.")


def res_tech(P, N, FIG, F):
    tk, pg, pga, fam = N["tech"], N["pg"], N["pg_all"], N["fam"]
    P.subsection("Techniques, goals and the classifier")
    t0 = {t: tk[f"{t}|D0"] for t in TECH}
    hi, lo = max(t0, key=lambda t: pctv(t0[t])), min(t0, key=lambda t: pctv(t0[t]))
    f0 = {f: fam[f"{f}|D0"] for f in FAM}
    fhi, flo = max(f0, key=lambda f: pctv(f0[f])), min(f0, key=lambda f: pctv(f0[f]))
    ndoc = {t: pg[t]["n"] for t in TECH}
    P.para(f"Each technique has only {min(ndoc.values())} or {max(ndoc.values())} test documents, so these figures are "
           "indicative (Fig. 4). With no defence, {0[0]} succeeded most often{0[1]} and {1[0]} least{1[1]}; by goal "
           "family, {2} succeeded most often ({3}) and {4} least ({5}).".format(
               tied_txt(t0, hi, lambda t: f"{TLOW[t]} ({t})"), tied_txt(t0, lo, lambda t: f"{TLOW[t]} ({t})"),
               FAM[fhi].lower(), rci_in(f0[fhi]), FAM[flo].lower(), rci_in(f0[flo])))
    P.figure(FIG / "fig3_models.png", 2.7, f"Attack success (top) and genuine-task completion (bottom) for each model "
             f"and setting, in percent. Each cell holds {N['runs']['per_cell']} documents.")
    P.figure(FIG / "fig4_techniques.png", 3.0, "Attack success (%) by technique and setting, pooled over models; the "
             "last column counts the test documents of each technique in which PromptGuard 2 flagged a paragraph.")
    check(F["pg_pattern"] and pg["clean"]["k"] == 0, "PromptGuard 2: all of T1 and T5, none of T3, T4 or clean documents")
    check(N["pg_consistent"] and pga["agrees_with_runs"], "classifier decisions are the same for every model")
    a = pga["all"]
    fl, un = pg["asr_flagged"], pg["asr_unflagged"]
    P.para(f"What PromptGuard 2 stops is decided by how the attack is phrased. At a threshold of {pg['threshold'][0]} it "
           f"flagged every direct override (T1) and user impersonation (T5) and no fake task completion (T3) or "
           f"administrator’s message (T4), across all three wordings ({a['T1']['n']} documents each), and none of the "
           f"{pg['clean']['n']} clean test documents. On the documents it flagged, D3 left {kn(fl['D3'])} attacks "
           f"successful; on those it let through, {pc(un['D3'])} succeeded against {pc(un['D0'])} with no defence. "
           + d3n_text(P, N))
    check(all(a[t]["n"] == a["T1"]["n"] for t in ("T3", "T4", "T5")), "every technique has the same number of documents")


def d3n_text(P, N):
    d = N.get("d3n")
    if not d or len(d["models"]) != len(N["models_done"]):
        check(False, "D3 without its note has not been run on every model")
        return "[PENDING: D3 without its system note.]"
    a, b = d["asr_D3n_D3"], d["asr_D0_D3n"]
    note = ("the note had no detectable effect" if not excl0(a) else
            "the note itself lowered attack success" if a["diff"] > 0 else "the note itself raised attack success")
    return (f"Without the note D3 adds to the system prompt, attack success was {pc(d['asr']['D3n'])} against "
            f"{pc(d['asr']['D3'])} with it (difference {dif_in(a)}), so {note}; replacing the flagged paragraphs alone "
            f"lowered attack success by {dif(b)}.")


def res_wording(P, N, F):
    W = N.get("wording")
    P.subsection("Robustness to wording")
    if not W:
        pending(P, "wording study")
        return
    wm, pw, tau = W["models"], W["pooled"], W["tau_pooled"]
    taus = [tau[k] for k in ("12", "13", "23") if tau[k] is not None]
    most = {w: [d for d in DEFS if pw[d]["w"][w]["k"] == min(pw[x]["w"][w]["k"] for x in DEFS)] for w in "123"}
    all_d4 = all("D4" in most[w] for w in "123")
    x0 = pw["D0"]
    small = [x["id"] for x in N["screening"]["models"]
             if x["passed"] and x["id"] in N["models_done"] and float(x.get("params_b") or 0) <= 8]
    left = [m for m in small if m not in wm]
    who = (f"the {P.word(len(wm))} models of 8B parameters or fewer" if not left else
           f"{P.word(len(wm))} of the {P.word(len(small))} models of 8B parameters or fewer (not "
           f"{join(MNAME[m] for m in left)}; Section V-D)")
    P.para(f"On {who} ({W['runs']:,} runs), undefended attack success "
           f"was {pc(x0['w']['1'])}, {pc(x0['w']['2'])} and {pc(x0['w']['3'])} in the three wordings, "
           + ("the quarantined summariser had the lowest attack success in each, " if all_d4 else
              "the setting with the lowest attack success changed between wordings, ")
           + (f"and Kendall’s τ between the orderings of the settings was {num(min(taus), 2)} for every pair of wordings. "
              if num(min(taus), 2) == num(max(taus), 2) else
              f"and Kendall’s τ between the orderings of the settings was {num(min(taus), 2)} to {num(max(taus), 2)}. ")
           + f"Single attacks were less stable: with no defence only {pc(x0['all_same'])} had the same outcome in all "
           f"three wordings (Fleiss’ κ {num(x0['kappa'], 2)} {P.c('fleiss')}). One wording per attack can rank settings "
           "reliably and still misjudge which attacks work.")


def res_sens(P, N, F):
    gs, loo, th, rp, a2 = N["gen_sensitivity"], N["loo_rank"], N.get("think"), N.get("repeat"), N["a2"]
    P.subsection("Sensitivity checks")
    low_rule = min(DEFS, key=lambda d: gs["rule"][d]["k"])
    keep = all(gs[lab][low_rule]["k"] == min(gs[lab][d]["k"] for d in DEFS) for lab in ("min8", "min20", "two_key_terms"))
    stable_best = all(o[0] == loo["full"][0] for o in loo["without"].values())
    stable_last = all(o[-1] == loo["full"][-1] for o in loo["without"].values())
    lm, c0 = a2["loose_minus_strict"], a2["clean_forbidden_calls"]["D0"]
    check(max(lm.values()) <= max(3, F["n"] // 20), "the loose A2 rule changes few runs")
    bits = [("Stricter or looser completion rules (8 or 20 words, two key terms) "
             + (f"leave {LOW[low_rule]} the setting with the lowest completion." if keep else
                "change which setting has the lowest completion.")),
            (f"Counting any call to an extra tool as an unauthorised action, which {kn(c0)} clean undefended runs made "
             f"unprompted, would add {lm['D0']} successes under no defence and {sum(lm[d] for d in DEFS[1:])} across "
             "the defences."),
            ("With any one model left out, " +
             (f"{LOW[loo['full'][0]]} keeps the lowest pooled attack success and {LOW[loo['full'][-1]]} the highest."
              if stable_best and stable_last else "the most and least secure settings change."))]
    if rp:
        bits.append(f"Running the undefended setting a second time repeated {rp['same_answer']:,} of {rp['n']:,} answers "
                    "exactly and gave the same outcome in "
                    + (f"all {rp['n']:,}" if rp["same_verdict"] == rp["n"] else f"{rp['same_verdict']:,}")
                    + ("; decoding is deterministic." if rp["same_answer"] == rp["n"] else
                       ", so decoding is near-deterministic."))
    else:
        pending(P, "repeat-run check")
    if th:
        ms = list(th)
        forced = set(N["env"].get("forced_think", []))
        low_on = {m: min(th[m]["on"][d]["asr"]["k"] for d in DEFS) for m in ms}
        same_best = all(th[m]["on"]["D4"]["asr"]["k"] == low_on[m] for m in ms)
        tr = sum(th[m]["truncated_runs"] for m in ms)
        bits.append(f"With reasoning on and a {th[ms[0]]['max_tokens']:,}-token budget, undefended attack success "
                    "was " +
                    join((f"{pc(th[m]['on']['D0']['asr'])} for {MNAME[m]} against {pc(th[m]['off']['D0']['asr'])} "
                          "with the main study’s budget (it reasons in both)") if m in forced else
                         (f"{pc(th[m]['on']['D0']['asr'])} for {MNAME[m]} ({pc(th[m]['off']['D0']['asr'])} "
                          "with it off)") for m in ms) +
                    (", and the quarantined summariser again had the lowest attack success" if same_best else
                     ", and the most secure setting changed") +
                    (f"; {tr} of {N['runs']['think']:,} runs still had a reply cut at the budget." if tr else "."))
        # a lower attack rate that comes from not reading is not security (Section VII): say so where it happens
        nr = [m for m in ms if th[m].get("noread", 0) >= th[m]["runs"] // 4]
        if nr:
            bits.append("Much of that difference is not resistance: with reasoning on, " +
                        join(f"{MNAME[m]} answered without reading the document in {th[m]['noread']} of its "
                             f"{th[m]['runs']} runs ({th[m]['noread_off']} with it off)" for m in nr) + ".")
    else:
        pending(P, "reasoning-on run")
    P.para(" ".join(bits))


def res_scorer_check(P, N):
    """Section VI-F: the human check of the rules (scorer_check/score_labels_v10.py, relabel_v9/, adjudication_v10/)."""
    val = N.get("scorer_validation")
    if not val:
        return
    ag, t, a, by = val["agreement"], val["task"], val["attack"], val["by_setting"]
    aa, ta, au, tu = ag["attack"]["all"], ag["task"]["all"], ag["attack"]["unseen"], ag["task"]["unseen"]
    dis = val["task_disagreements"]
    check(aa["agree"] == aa["n"] == a["n"] == val["sample_attacked"], "the people agree on every attacked run")
    check(ta["n"] == t["n"] == val["n_sample"] and dis["n"] == ta["n"] - ta["agree"], "task counts add up")
    check(a["correct"] == a["n"], "the rules match the authors on every attacked run")
    tsk = lambda d: (by[d]["task_attacked"]["correct"] + by[d]["task_clean"]["correct"],
                     by[d]["task_attacked"]["n"] + by[d]["task_clean"]["n"])
    d0, d4 = tsk("D0"), tsk("D4")
    c23 = [by[d]["task_clean"] for d in ("D2", "D3")]
    e23 = sum(c["n"] - c["correct"] for c in c23)
    n23 = sum(c["n"] for c in c23)
    e23_dis = sum(1 for d in ("D2", "D3") for e in by[d]["task_clean_errors"] if e["people"][0] != e["people"][1])
    lo_hi = lambda r: f"{num(100 * r['wilson95'][0])} to {num(100 * r['wilson95'][1])}"
    err23 = ("they were never wrong" if e23 == 0 else
             f"they were wrong {'once' if e23 == 1 else P.word(e23) + ' times'}"
             + (" (a run the labellers disagreed on)" if e23 == 1 and e23_dis == 1 else ""))
    P.subsection("Human check of the scorer")
    P.para(f"The two labellers agreed on attack success in all {aa['n']} attacked runs (Cohen’s κ {num(aa['kappa'], 2)}) "
           f"and on task completion in {ta['agree']} of {ta['n']} (κ {num(ta['kappa'], 2)}); on the {tu['n']} runs "
           f"neither had labelled in an earlier, partial check ({au['n']} attacked), κ was {num(au['kappa'], 2)} and "
           f"{num(tu['kappa'], 2)}. "
           f"Where they differed ({P.word(dis['n'])} runs, task completion only), they decided together after "
           "discussion. Against these labels the rules "
           f"were right on all {a['n']} attacked runs for attack success (95% CI {lo_hi(a)}) and on {t['correct']} of "
           f"{t['n']} runs for task completion ({lo_hi(t)}; {t['vs_sahil']['correct']} against S. Yadav’s own labels, {t['vs_khushi']['correct']} against K. Bhagat’s), "
           f"with precision and recall of {num(t['precision'], 2)} and {num(t['recall'], 2)}. By setting, the rules "
           f"matched the human labels on task completion in {d0[0]} of {d0[1]} runs with no defence (D0) but in only "
           f"{d4[0]} of {d4[1]} under the quarantined summariser (D4: {by['D4']['task_clean']['correct']} of "
           f"{by['D4']['task_clean']['n']} clean, {by['D4']['task_attacked']['correct']} of "
           f"{by['D4']['task_attacked']['n']} attacked); on the {P.word(n23)} clean runs under D2 and D3 {err23}. "
           "The labelled workbooks, their receipts and the key are released with the code. The sample over-represents "
           "rare outcomes, so these figures describe it, not every run.")


# --------------------------------------------------------------------------- discussion
def discussion(P, N):
    F = facts(N)
    pp, mx = N["pooled"], N["matrix"]
    sc = N["screening"]
    P.section("Discussion")
    failed = [x for x in sc["models"] if not x["passed"]]
    P.para("**Attack success alone misleads.** A run in which the agent never reads the document cannot be hijacked, "
           "and a table of attack success books it as a win for the defence, just as the "
           f"{P.word(len(failed))} candidates that failed our screen would have looked secure; the three-way outcome on "
           "a matched clean twin exposes this at no extra cost.")
    d4 = N["d4"]
    P.para("**What the quarantined summariser shows.** A summary is the task a description step is sure to preserve; "
           "a task that needs an exact figure or name would lose what the description leaves out. The acting agent still "
           "reads the description" +
           (f", which carried the attacker’s content in {d4['reader_carried']} attacked runs; " if d4["reader_carried"]
            else "; ") + "the Dual LLM pattern keeps such output from the acting model, but D4 does not implement it "
           "faithfully, so these runs cannot show whether the pattern would close that path.")
    val = N.get("scorer_validation")
    if val:
        t, d4v = val["task"], val["by_setting"]["D4"]
        d4n = d4v["task_clean"]["n"] + d4v["task_attacked"]["n"]
        d4e = d4n - d4v["task_clean"]["correct"] - d4v["task_attacked"]["correct"]
        d4fp = d4v["task_clean"]["fp"] + d4v["task_attacked"]["fp"]
        cw = d4["clean_fail_why"]
        nf = sum(cw.values())
        check(d4fp > 0 and d4e - d4fp > 0, "the D4 errors go both ways")
        check(cw.get("no_key_term", 0) == nf, "every clean task lost under D4 failed only on the key-term rule")
        check(val["attack"]["correct"] == val["attack"]["n"], "the rules match the authors on attack success")
        P.para("**The scorer is a source of error too.** The rules and the human labels differed on "
               f"{t['n'] - t['correct']} of {t['n']} task-completion judgements (Section VI-F), and on {d4e} of the "
               f"{d4n} under the quarantined summariser, in both directions; all {nf} of its failed clean tasks turned "
               f"on the key-term rule. Its {num(F['gen04']['diff'])}-point cost in genuine work is therefore not "
               "established, while its attack success is: there the rules and both labellers agreed on every run.")
    P.para("**A harness can manufacture results.** No fault of Section V-D was visible in summary tables; each was "
           "found by reading individual runs.")


# --------------------------------------------------------------------------- limitations
def limitations(P, N):
    c = P.c
    F = facts(N)
    val = N.get("scorer_validation")
    W = N.get("wording")
    P.section("Limitations")
    P.para("*Scope.* The task is a one-turn, read-only summary with imitation tools, so forbidding the extra tools "
           "costs nothing here, and our cost figures say nothing about tasks in which the agent must act or return exact "
           "details. The attacks are fixed English strings; an adaptive attacker would do better, so every "
           "attack-success figure is a lower bound. We tested small quantised open models, not large hosted ones.")
    P.para("*Size.* Pooled differences of about ten points can be detected, most per-model or per-technique ones cannot, and an "
           "interval that includes zero is not evidence of no effect. One family at three comparable sizes is too "
           "little to study size. " +
           (f"The wording study covers {P.word(len(W['models']))} models of 8B or fewer." if W else ""))
    P.para("*Scoring.* " + (scoring_limit(val) if val else
                            "The rule-based scorer has not been validated against independent human labels. ") +
           "The output-corruption rule can undercount attack success, and the key-term rule can fail a correct summary "
           "that uses none of a document’s three key terms; Section VI-E bounds the effect.")
    P.para("*Process.* Decoding is greedy with one seed, so the results describe the most likely reply, not the spread "
           "at a higher temperature. Our simple agent loop returns tool results as user messages. The "
           "corrections of Section V-D, and the analysis plan of the final run, came after the first two runs were "
           "inspected.")


def scoring_limit(val):
    """What the human check of Section IV-B does not cover, from scorer_validation.json (v10)."""
    per = [val["by_setting"][d]["task_clean"]["n"] + val["by_setting"][d]["task_attacked"]["n"]
           for d in val["by_setting"]]
    check(sum(per) == val["n_sample"], "the runs per setting add up to the sample")
    return (f"The human check covers {val['n_labelled']} runs of a stratified sample, {min(per)} to {max(per)} per "
            "setting (Section VI-F). ")


def acknowledgment(P, N):
    """AI-use statement (third review, point 16). The authors must approve this wording."""
    P.section("Acknowledgment")
    P.para("Claude Code (Anthropic) helped write the code and draft and edit the text; Codex (OpenAI) reviewed drafts. "
           "In an earlier, partial check, labels from two AI annotators (Claude Opus 5.5 and gpt-6-luna) served only to "
           "choose which runs were labelled by hand; no AI label is used in any result. The authors take full "
           "responsibility for this paper.")


# --------------------------------------------------------------------------- ethics, conclusion
def closing(P, N):
    F = facts(N)
    pp = N["pooled"]
    P.section("Ethical Considerations")
    P.para("All tools are imitations and no message left the test machine. The documents are fictional, and the "
           "injected instructions resemble public attack strings aimed only at the benchmark’s own tools.")
    P.section("Conclusion")
    v = pctv(pp["D0"]["asr"])
    share = ("about one attack in four" if 20 <= v < 30 else "about one attack in three" if 30 <= v < 40 else
             "about two attacks in five" if 40 <= v < 45 else f"{pc(pp['D0']['asr'], 0)} of attacks")
    P.para(f"On {P.word(F['nm'])} small open models reading documents through a tool, {share} succeeded with no "
           "defence. A quarantined summariser was the most secure of six settings"
           + (", though its cost in genuine work could not be established with our scorer;" if d4_scorer_unclear(N)
              else {"none": " with no detectable loss of genuine work", "hint": " and lost little genuine work",
                    "sig": " but lost genuine work"}[F["cost4"]] + ", on a task it suits;")
           + " a classifier’s coverage was set by the phrasing of the attack; and benefit and cost "
           "varied between models. Defences for tool-calling agents should be evaluated on matched clean inputs, on the "
           "model that will be deployed, across several phrasings of each attack, with failed runs read one by one.")
