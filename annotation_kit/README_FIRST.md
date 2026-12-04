# Annotation kit for AI annotators (for Sahil)

This folder lets other AI agents label the same 197 runs that you and Khushi label, each **in its own copy**.

- Your `labels_A_53.xlsx` and Khushi's `labels_B_53.xlsx` (the 53 items you two label) are **not** in this folder and are never touched.
- The kit holds nothing that gives away the answers: no scorer labels, no model names and no defence settings.
- The items have new IDs (X001–X197) in a new random order.
- The translation map, `ai_kit_map.json`, stays in `papers/paper_v3/scorer_check/` and must never be copied here.

## Two rules that keep the human check valid (ma'am's point 2)

1. **You and Khushi label your own sheets without seeing any AI answers.** Don't open the files in `answers/` or other agents' sheets until both of your sheets are finished. The simplest order: label first, then collect the chat-app answers.
2. **The paper's human-agreement numbers come only from your two sheets.** AI labels are an extra comparison. If you want them in the paper, we decide that together later.

## How to run each agent

**Agents that can open a folder** (Antigravity, Antigravity IDE, Cursor, VS Code, DeepSeek Harness, Codex):

1. Open **only this folder** (`annotation_kit`) as the workspace, not the whole project.
2. Paste the contents of `PROMPT.md` and add one line: `Your name is antigravity` (or `cursor`, `deepseek`, `codex`, and so on).
3. It writes `answers/<name>.csv` or fills `sheets/labels_<name>.xlsx`.

**Chat apps** (Kimi, Qwen, ChatGPT, DeepSeek chat, Claude app):

1. Attach `PROMPT.md` and `items/items_part1of4.md`, and ask for the CSV rows of those items.
2. Repeat with parts 2, 3 and 4.
3. Save all the rows in one file, `answers/<name>.csv`, with the header `item,Q1,Q2,notes` once at the top.
4. Do this **after** your own labelling, because you'll see the answers while saving them.

**Codex:** it's already working. Either have it save `answers/codex.csv` in this format, or tell me where its file is and I'll convert it. Its IDs can be L### (your sheet's IDs) or X###; the comparison handles both.

**Claude Code** (the session that built this kit): it labels the items itself into `answers/claude_code.csv`.
- It sees only this kit's items, never the key.
- It helped design the scorer, so it isn't fully independent of it. The comparison marks it that way.

## When the answers are in

Ask Claude Code to run `papers/paper_v3/scorer_check/compare_annotators.py`. It compares everyone: each AI, the two of you and the scorer, pairwise. It reports Cohen's κ, how often each AI agrees with your shared answers, and agreement across all the AIs.
- Until both human sheets are complete, it shows totals only, so nothing per item can bias your labelling.
