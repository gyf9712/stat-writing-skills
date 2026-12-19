---
name: stat-theory-polish
description: Polish the readability of existing theorem statements and proofs in a statistics or ML-theory manuscript so they read the way an expert human writes for JASA, AoS, JRSS-B or Biometrika, without changing the mathematics and without making them longer: a polish never lengthens the theory text, and every supplement item must serve the main line. Statements open with their hypotheses and display the conclusion, one claim per main-text result. Proofs open with their first real move, run in paragraphs that each close one obligation, cite standard tools by name instead of re-proving them, reuse earlier displays instead of re-deriving, separate the standard from the new, close at the target display, and keep every proof obligation discharged. Also owns the formal-statement pass (equivalence-preserving formalization). Use when the user says "polish theorems", "polish proofs", "proof readability", "make the proofs read like a human wrote them", "理论可读性", "证明可读性", "润色定理", "润色证明", or after stat-paper-write drafts the theory section or supplement.
version: 1.1.0
author: stat-skills
allowed-tools: Bash(*), Read, Write, Edit, Grep, Glob, Agent, WebSearch, WebFetch, mcp__codex__codex, mcp__codex__codex-reply
---

# Theorem and Proof Readability Polish

Rewrites how theory reads, never what it says. The style is the one standard that drafting also
follows: "Mathematical Register and Readability (Big Four)", "Human proof structure", "Concise
proofs" and "One main line" in `../stat-shared-references/stat-theory-writing.md`. Read them
before editing; this file is the polish workflow and its guardrails. A polished paper is shorter,
never longer.

## Context: $ARGUMENTS

## Scope

| This skill owns | Route elsewhere |
|---|---|
| Theorem, lemma, proposition, corollary and assumption statements; proofs and proof sketches; the remark right after a result | Prose outside theory (introduction, discussion, simulations) → `/stat-polishing` |
| The formal-statement pass (`references/formal-statement-pass.md`) | A wrong or incomplete step found while polishing → `/proofcheck`, then `/proof-repair` |
| Moving steps into lemmas or the supplement, with credit and labels intact | A result that has no proof → `/proof-writer` |

## Hard rules

- **The mathematics is frozen.** Hypotheses, quantifiers, constants, rates, probability modes and
  conclusions do not change. A rewrite that touches any of them is semantic, even a harmless
  fix such as quantifying an unbound $\delta$. It is written as a proposal in an
  `EQUIVALENCE_LEDGER.md` row (`../stat-shared-references/equivalence-ledger-protocol.md`) while
  the manuscript keeps the original text, and it is applied only after the author approves that
  row.
- **Never longer.** The theory text must not grow. It is measured on the matched inventory of
  Step 0, which holds every theory-bearing passage and every passage the polish adds, so a cut in
  simulation or discussion prose never pays for an added proof line. `theory_polish_check.py` FAILs net growth
  of its counted region, with no tolerance and no waiver; that region is coarser than the
  inventory, and Step 7 enforces non-growth on the inventory itself. Aim for a net cut. If a real
  gap needs more words, it goes through `/proofcheck` and `/proof-repair` first, and you polish the
  repaired version.
- **Preserve every proof obligation and approved claim.** A step leaving a proof moves to a lemma,
  the supplement or a citation. The one deletion allowed is a re-proof of a standard tool whose
  named citation discharges the same obligation; the proof package keeps the derivation. A stated
  conclusion (a result, a stronger form of one, a negative result, an announced extension) leaves
  the paper only with the author's explicit approval, even when nothing uses it; an unused
  derivation is cut freely. Record every label change, relocation and replacement in `POLISH_MAP.json`.
- **Known results follow the register** (`../stat-shared-references/proof-architecture-register.md`).
  A whitelisted standard tool (`proof-strategy.md`) is cited by name and its re-proof deleted.
  Otherwise: `IMPORT` (with its lock row), the citation replaces the re-derivation only;
  `REPROVE_ATTRIBUTED`, keep the proof at its Location, with credit; `NOT_SAME`, keep it and do
  not claim the known result; `PENDING`, leave it. With no register, keep a non-standard
  re-derivation. Citing removes a tool's proof, never the check that the paper's setting meets its
  hypotheses or the step from its conclusion to the consequence used. A citation needs an existing
  admissible lock row for that site; this skill writes no lock row. Without one, keep the
  derivation and report the candidate to the lock owners; only a transformation the author asked
  for that cannot proceed without it is BLOCKED.
- **One main line, applied to an existing paper.** Never cut a stated conclusion without the
  author's approval: list the candidates in the report. Unused derivations go to the author's
  private notes, never into the supplement. Never add a pointer or a citation only to make a unit
  reachable.
- **No new gap-hiding phrases**, and every added item (lemma, stage, remark, corollary) is paid
  for out of the budget.
- **Keep the original label on the principal claim** when splitting a result.
- **No defensive prose.** Remarks, lead-ins and proof sentences that pre-empt an objection,
  excuse an assumption or recount an earlier draft are cut or restated as what holds
  (`../stat-shared-references/stat-style-discipline.md`, "Defensive Prose"). Hypotheses and
  negative results stay, and text inside a statement still follows the frozen-mathematics rule.

## Run order

**0. Dependencies and baseline.** This workflow runs scripts and protocols that `stat-theory-skills`
v1.18.0 or later installs in the same skills root. Check before editing: `theory_polish_check.py --help`
lists `--before-main-aux`, and `codex-protocol.md` pins `gpt-6.3-astra` at `medium`. If either
fails, stop: the polish is BLOCKED until the sibling is updated.

Identify the active sources (every `\input` resolves; reconcile conditional or generated inputs by
hand), whether the supplement is separate, a linked appendix included in the main file, or a linked
appendix compiled as its own file, and the build command. Before the
first build or edit, copy every semantic build input into `polish_backup/<YYYYMMDD-HHMM>/`, keeping
the directory layout: the manuscript `.tex` files, local `.sty`, `.cls` and macro files, and
generated inputs, with a hash list. Build until the references are stable (no undefined reference,
no rerun request), and keep the warnings, PDFs and `.aux` files. Record the inventory that Step 7
compares: every theory-bearing passage (statements, proofs, remarks, and setup or derivations in the
theory sections and the supplement), each with its cost in word-equivalents
(`references/map-and-check.md`, "Counting the inventory"). A passage the polish adds joins it with
a zero baseline. If the baseline cannot be built
again from the backup, or the inventory cannot be made complete, the affected work is BLOCKED.

**1. Index and trace.** Run `proof_index.py` on the snapshot for the inventory and the proof
attribution: on each document alone when the supplement is separate (a label reused in the other
document can hide a cycle). A linked appendix gets one run: on the main file alone when it includes
the appendix (`proof_index.py` follows `\input`), on both files when the appendix is its own file.
With a separate supplement,
then join the two inventories into one graph whose nodes carry their document (`main:`,
`supplement:`), resolve the printed cross-references by hand ("Proof of Theorem 1 of the main
paper", "Lemma S.2"), and check the joined graph for cycles. Pick the scope: by default every
main-text result and its proof, then the supplement. Read `PROOF_ARCHITECTURE.md` if it exists.
`proof_index.py` sees one document, so for a supplement proof titled by a printed number ignore the
owner it guesses: `theory_polish_check.py` settles those through the fresh `.aux` files.

```powershell
$SR = "$HOME\.claude\skills\stat-shared-references\scripts"   # the installed skills root
$S = "polish_backup/<stamp>"
# separate supplement: one run per document
uv run python "$SR\proof_index.py" --main $S/main.tex --json-out audit/proof_index_main.json
uv run python "$SR\proof_index.py" --main $S/supplement.tex --json-out audit/proof_index_supplement.json
# linked appendix included by \input: one run on the main file
uv run python "$SR\proof_index.py" --main $S/main.tex --json-out audit/proof_index.json
# linked appendix as its own file: one run, with the mode given explicitly
uv run python "$SR\proof_index.py" --main $S/main.tex --supplement $S/supplement.tex --supplement-mode linked-appendix --json-out audit/proof_index.json
```

Before removing, merging, replacing or materially moving a result, trace its uses in both documents:
proof dependencies, mentions, statement references, printed numbers, and the equations, subparts
and verbal handles that other proofs use. Write one row per affected use in the working notes:

| Unit or passage | Affected use | Consequence to keep | Where it survives, with evidence |
|---|---|---|---|

`POLISH_MAP.json` stays the record of what was done; reconcile the two in the report. Make no
structural change to a labeled unit that the map cannot represent: two results merge only as a fold or a replacement, a secondary
claim leaves a statement only as a corollary in `splits`, and a lemma becomes a bare equation or a
claim becomes a remark nowhere.

**2. Statement pass, result by result.** Apply the register's statement rules and its per-theorem
micro-check (a)–(e). The common edits:
- Open with the hypotheses (`Under Assumptions~\ref{...},` or `Suppose that ... . Then`).
- Move definitions and motivation before the environment.
- Display the load-bearing conclusion, and display or label each substantive condition.
- Split a stack only when its parts are separable and splitting repeats no argument. The
  principal claim keeps the label, and each secondary claim becomes an immediate corollary. Never
  drop one; if the main line does not need it, flag it for the author.
- Add an interpretation after a result only if none exists and it says what the statement cannot.

Apply Layer 3 of `../stat-shared-references/stat-notation-audit.md` to names in statements and proofs.
Route renames of formal objects through `references/formal-statement-pass.md`, cosmetic ones included.
A concept rename leaves LaTeX labels unchanged; a label change goes in `POLISH_MAP.json`.

Classify every edit as layout-only or semantic. Layout-only edits of this step are applied
directly, except formal-object renames, which follow the pass above. A semantic edit, and any pass the author asks for to bring statements to the venue's
register, runs the formal-statement pass (`references/formal-statement-pass.md`) with its gates.

**3. Proof pass, proof by proof.** Apply "Full proofs", "Human proof structure" and "Concise
proofs". Compress a unit where it stands before moving what remains; a move is not a saving. Cut
first: re-proofs of standard tools, re-derivations of earlier displays, restatements of main-text
results, opening narration, recaps, and the supplement unit of a corollary or analogous result once
you have verified that its substitution, symmetry, uniformity and probability accounting carry over
(where one of them needs an argument, the full proof stays). Then restructure: prose transitions
for bullet lists and bare `Step k` labels, one logical unit per display, a lemma only where it pays
(follow `EXTRACT` rows). The observed proof lengths in `stat-theory-writing.md` are guidance, not
caps.

Then the supplement as a whole, under "Fewer formal results", "Supplement layout" and "The supplement
assumes the main text" in `stat-theory-writing.md`:
- *Results.* List every appendix or supplement result with its consumers, and decide for each: keep,
  cite, cut or fold. Cut only unused derivations; a stated conclusion without a consumer stays
  unless the author approves its removal. Give one line of reason for each single-use result kept.
  Folding is the default for a single-use result, not a duty.
- *Order.* Main proofs first, auxiliary arguments after them.
- *Setup.* For each sentence of shared setup decide: point to the main text, move to the first use, or
  delete. Removing a sentence that carries a hypothesis, a derived fact or a convention goes to the
  preservation review. Report any shared setup kept, with its reason.
- *Report* the number of formal results before and after (`formal_result_count`).

Record every structural change to a labeled unit in `POLISH_MAP.json` (entries, contracts and an
example in `references/map-and-check.md`). An inline deletion goes in the Step 1 trace and, when it
carried an obligation, through the preservation review.

**4. Follow-through.** New follow-through decisions default to `NONE`. An existing `INCLUDE` row
appears at its Location label, only as a main-text remark of one to three sentences or as a
corollary that the main line uses; never as a supplement side result. A corollary needing more
than a few lines goes to `/proof-writer`.

**5. Check.** Run `theory_polish_check.py` and `latex_audit.py` as in `references/map-and-check.md`.
Resolve every FAIL and decide every REVIEW by the remediation listed there. CANDIDATE findings are
style signals; fix them where the rules agree. `fold_candidate` lists the single-use results: each
ends as a fold or as a kept result with its reason.

**6. Independent review.** Two separate questions, under `../stat-shared-references/codex-protocol.md`
(the pin checked in Step 0, read-only):
- *Statement equivalence.* For each retained statement that changed, in the main text or the
  supplement, and for each changed assumption or definition, send Codex the before and after
  statements (split parts together) with the definitions and assumptions each uses, in their before
  and after form, and this prompt: "Are these two statements logically equivalent? Check hypotheses,
  quantifier order, constants and their dependence, probability mode, regime. Answer EQUIVALENT or
  NOT, naming the first difference." A NOT is reverted. A change meant as a correction, or one that
  gives up strength on purpose, is the author's decision: stop polishing that result until the
  author approves it and `/proofcheck` has run.
- *Proof preservation.* Every proof edit beyond layout, and every changed assumption, definition or
  auxiliary statement that feeds a proof, goes through `references/preservation-review.md`: one
  verdict per argument, PRESERVED or LOST. LOST reverts the transformation and its dependents.

An unavailable, failed, timed-out or inconclusive review leaves that work BLOCKED: no substitute
reviewer, no final PASS. A PRESERVED verdict never authorizes a semantic change.

**7. Final acceptance and report.** Every polish, in proportion to what changed, against the
original snapshot: build every compiled document until the references are stable and rerun Step 5
with the fresh `.aux` files; rerun `proof_index.py` on the final sources in the Step 1 mode and check the
joined graph for cycles; reconcile the trace with every removal, rename, split and relocation in the
map; confirm citation evidence, review coverage of the final versions, ledger approvals and required
proofchecks; check non-growth on the matched theory inventory of Step 0, reconciling any theory text
moved across the checker's counted boundary; check every output PDF and the affected pages; and search the
active sources for retired labels, obsolete passages and stale printed references. An edit corrected
or reverted on the way reruns its checks and reviews before acceptance. For an extensive
interdependent polish, work in recoverable groups (one coherent transformation with its consumers,
then Steps 5 and 6, compiling before the `.aux`-based checks) and keep one cumulative report.

Report the results touched (statement, proof, moved), the checker summary, the inventory totals
before and after, the ledger rows added, each review (passage, thread id, attempted falsification,
verdict, resolution), the stated conclusions awaiting the author's decision, BLOCKED items, and
every item routed to another skill.

## Stop conditions

- A gap-hiding phrase covers a step:
  - If the step is an established inference left unstated and closes in one display that you
    verify, replace the phrase with that display, send the proof through the preservation review,
    and list the result for `/proofcheck`.
  - If the argument is missing, needs more, or looks wrong, stop polishing that proof and route it
    to `/proofcheck`.
- The independent reviewer is unavailable, or the pin of Step 0 does not hold: the work waiting on
  it is BLOCKED.
- A planned follow-through result needs a real proof: route it to `/proof-writer`.
- A clearer statement would need a different hypothesis: flag it for the author; never apply it.
