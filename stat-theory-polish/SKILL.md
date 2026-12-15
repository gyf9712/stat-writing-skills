---
name: stat-theory-polish
description: Polish the readability of existing theorem statements and proofs in a statistics or ML-theory manuscript so they read the way an expert human writes for JASA, AoS, JRSS-B or Biometrika, without changing the mathematics and without making them longer: a polish never lengthens the theory text, and every supplement item must serve the main line. Statements open with their hypotheses and display the conclusion, one claim per main-text result. Proofs open with their first real move, run in paragraphs that each close one obligation, cite standard tools by name instead of re-proving them, reuse earlier displays instead of re-deriving, separate the standard from the new, close at the target display, and keep every proof obligation discharged. Also owns the formal-statement pass (equivalence-preserving formalization). Use when the user says "polish theorems", "polish proofs", "proof readability", "make the proofs read like a human wrote them", "理论可读性", "证明可读性", "润色定理", "润色证明", or after stat-paper-write drafts the theory section or supplement.
version: 1.0.0
author: stat-skills
allowed-tools: Bash(*), Read, Write, Edit, Grep, Glob, Agent, mcp__codex__codex, mcp__codex__codex-reply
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
- **Never longer.** The theory text must not grow: `theory_polish_check.py` FAILs any net growth,
  with no tolerance and no waiver. Aim for a net cut. If a real gap needs more words, it goes
  through `/proofcheck` and `/proof-repair` first, and you polish the repaired version.
- **Preserve every proof obligation and approved claim.** A step leaving a proof moves to a lemma,
  the supplement or a citation. The one deletion allowed is a re-proof of a standard tool whose
  named citation discharges the same obligation; the proof package keeps the derivation. Record
  every rename, relocation and replacement in `POLISH_MAP.json`.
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
- **One main line, applied to an existing paper.** Never cut a main-text result: removing a
  conclusion is the author's decision, so list candidates in the report. Cut side branches to the
  author's private notes, never into the supplement.
- **No new gap-hiding phrases**, and every added item (lemma, stage, remark, corollary) is paid
  for out of the budget.
- **Keep the original label on the principal claim** when splitting a result.
- **No defensive prose.** Remarks, lead-ins and proof sentences that pre-empt an objection,
  excuse an assumption or recount an earlier draft are cut or restated as what holds
  (`../stat-shared-references/stat-style-discipline.md`, "Defensive Prose"). Hypotheses and
  negative results stay, and text inside a statement still follows the frozen-mathematics rule.

## Run order

**0. Baseline.** Identify the active sources (every `\input` resolves; reconcile conditional or
generated inputs by hand), whether the supplement is separate or a linked appendix, and the build
command. Copy every manuscript `.tex` file into `polish_backup/<YYYYMMDD-HHMM>/`, keeping the
directory layout, before the first build or edit. Then build once, keep the warnings and PDFs, and copy
the `.aux` files into the backup. If the inventory cannot be made complete, the affected work is BLOCKED.

**1. Index and trace.** Run `proof_index.py` on the snapshot for the inventory and the proof
attribution: on each document alone when the supplement is separate (a label reused in the other
document can hide a cycle), on both together for a linked appendix. Pick the scope: by default every
main-text result and its proof, then the supplement. Read `PROOF_ARCHITECTURE.md` if it exists.
`proof_index.py` sees one document, so for a supplement proof titled by a printed number ("Proof of
Theorem 1 of the main paper", "Proof of Lemma S.2") ignore the owner it guesses:
`theory_polish_check.py` settles those through the fresh `.aux` files.

```powershell
$PI = "C:\Users\yguo12\.claude\skills\stat-shared-references\scripts\proof_index.py"
$S = "polish_backup/<stamp>"
# separate supplement: one run per document
uv run python $PI --main $S/main.tex --json-out audit/proof_index_main.json
uv run python $PI --main $S/supplement.tex --json-out audit/proof_index_supplement.json
# linked appendix: one run, with the mode given explicitly
uv run python $PI --main $S/main.tex --supplement $S/supplement.tex --supplement-mode linked-appendix --json-out audit/proof_index.json
```

Before removing, merging, replacing or materially moving a result, trace its uses in both documents:
proof dependencies, mentions, statement references, printed numbers, and the equations, subparts
and verbal handles that other proofs use. Write one row per affected use in the working notes:

| Unit or passage | Affected use | Consequence to keep | Where it survives, with evidence |
|---|---|---|---|

`POLISH_MAP.json` stays the record of what was done; reconcile the two in the report. Make no
removal the map cannot represent. A lemma may be folded only under the `folds` contract (Step 3);
turning a lemma into a bare equation is not supported.

**2. Statement pass, result by result.** Apply the register's statement rules and its per-theorem
micro-check (a)–(e). The common edits:
- Open with the hypotheses (`Under Assumptions~\ref{...},` or `Suppose that ... . Then`).
- Move definitions and motivation before the environment.
- Display the load-bearing conclusion, and display or label each substantive condition.
- Split a stack only when its parts are separable and splitting repeats no argument. The
  principal claim keeps the label, and each secondary claim becomes an immediate corollary or a
  one-sentence remark. Never drop one; if the main line does not need it, flag it for the author.
- Add an interpretation after a result only if none exists and it says what the statement cannot.

Classify every edit as layout-only or semantic. For a semantic edit, apply the formal-statement
pass (`references/formal-statement-pass.md`).

**3. Proof pass, proof by proof.** Apply "Full proofs", "Human proof structure" and "Concise
proofs". Compress a unit where it stands before moving what remains; a move is not a saving. Cut
first: re-proofs of standard tools, supplement units for corollaries and analogous results,
re-derivations of earlier displays, restatements of main-text results, opening narration, recaps. Then restructure: prose transitions for bullet lists and bare `Step k` labels,
one logical unit per display, a lemma only where it pays (follow `EXTRACT` rows). Compare with the
observed numbers there (CFQY median: lemma proofs 15 lines, main proofs 37); they are guidance,
not caps.

Then the supplement as a whole, under "Fewer formal results", "Supplement layout" and "The supplement
assumes the main text" in `stat-theory-writing.md`:
- *Results.* List every appendix or supplement result with its consumers, and decide for each: keep,
  cite, cut, merge or fold. Give one line of reason for each single-use result kept. Folding is the
  default for a single-use result, not a duty.
- *Order.* Main proofs first, auxiliary arguments after them.
- *Setup.* For each sentence of shared setup decide: point to the main text, move to the first use, or
  delete. Removing a sentence that carries a hypothesis, a derived fact or a convention goes to the
  preservation review. Report any shared setup kept, with its reason.
- *Report* the number of formal results before and after (`formal_result_count`).

Record in `POLISH_MAP.json`:
- `renames`: every label change;
- `relocations`: every main result whose proof sits at a restated, labeled copy in a separate
  supplement. A proof titled "Proof of Theorem 1 of the main paper" needs none: the checker credits it
  through the compiled main `.aux`;
- `unrestated`: every restated copy of a main-text result, assumption or definition that was dropped,
  mapped to the original. The statements and their hypotheses must agree, and a result's proof stays in
  the supplement under that title. Point every other use to the main text, in words
  that say "of the main paper";
- `folds`: every auxiliary result absorbed by the one proof that used it, mapped to its immediate
  consumer, both named as before the polish. The consumer's final proof must still use every input of
  the folded proof directly. `D -> L -> T` is two entries and is accepted or rejected as a whole. A
  folded result, its host and its inputs take no cut, split or replacement in the same pass;
- `replacements`: every appendix or supplement auxiliary unit deleted in favour of another label,
  a citation (`by: citation`, a lock site; run the check with `--lock`) or a whitelisted schema
  (`by: schema`, a name from `SCHEMA_WHITELIST`). A citation or schema also needs
  `package_obligation`, `<path>#O<k>` relative to the map, closed `CLOSED-LOCAL`: the package keeps
  the derivation the paper drops. A main-text unit is never replaced;
- `cuts`: every unused appendix or supplement unit cut as a side branch, with the reason;
- `splits`: every stack split into new corollaries, so the equivalence check compares them
  together.

```json
{"renames": {"lem:old": "lem:new"},
 "relocations": {"thm:main": "supplement:thm:main-S"},
 "replacements": {"supplement:lem:hoeffding": {"by": "schema", "target": "Hoeffding",
                                               "package_obligation": "PROOF_PACKAGE_thm1.md#O3"}},
 "unrestated": {"supplement:thm:rate-S": "main:thm:rate"},
 "folds": {"supplement:lem:remainder": "supplement:thm:main-S"},
 "cuts": {"supplement:lem:subg": "unused extension to sub-Gaussian noise"},
 "splits": {"thm:main": ["cor:consistency", "cor:mean"]}}
```

**4. Follow-through.** New follow-through decisions default to `NONE`. An existing `INCLUDE` row
appears at its Location label, only as a main-text remark of one to three sentences or as a
corollary that the main line uses; never as a supplement side result. A corollary needing more
than a few lines goes to `/proof-writer`.

**5. Check.** Resolve every FAIL, and decide every REVIEW before finishing:
- `statement_changed`: confirm the edit is layout-only, or attach a ledger row.
- `hypothesis_reference_changed`: attach a ledger row.
- `dependency_closure_lost`: confirm the dependency is now cited or obsolete, or restore it.
- `proof_coverage_uncertain`: give the proof an explicit title.
- `theory_length_grew` (FAIL): cut until the total is at most the original.
- `supplement_orphan_unit` / `supplement_orphan_section` (FAIL): cut the side branch, or make the
  main line use it and point to it.
- `section_pointer_unverified`: compile, then pass the `.aux`.
- `relocation_unverified`, `replacement_*`: correct the map entry or the package reference, use an
  existing admissible lock row, or keep the unit and report the citation candidate.
- `fold_invalid`, `unrestated_invalid` (FAIL): restore the result, or correct the proof or the map.
  `fold_unverified`, `unrestated_unverified`: settle the named use in the preservation review.
- `proof_title_unresolved`, `baseline_proof_uncertain`: compile, pass the `.aux` of that side, and give
  the proof the exact title "Proof of Theorem 1 of the main paper".
- `technical_before_main_proofs`: move the auxiliary proof after the main ones, or record why the
  reader needs it earlier.
- `ref_type_mismatch` (FAIL): correct the result word before the `\ref`.
- `counted_scope_changed`: reconcile the theory text that crossed into or out of the counted
  region before calling the difference a saving. The check is a heuristic; Step 7 reconciles moved
  theory text even when it is silent.

CANDIDATE findings are style signals; fix them where the rules agree. `fold_candidate` lists the
single-use results: each ends as a fold or as a kept result with its reason.

```powershell
uv run python "C:\Users\yguo12\.claude\skills\stat-shared-references\scripts\theory_polish_check.py" --before-main polish_backup/<stamp>/main.tex --after-main main.tex --before-supplement polish_backup/<stamp>/supplement.tex --after-supplement supplement.tex --map POLISH_MAP.json --register PROOF_ARCHITECTURE.md --lock papers/<project>/cited_results.lock.md --main-aux main.aux --supplement-aux supplement.aux --before-main-aux polish_backup/<stamp>/main.aux --before-supplement-aux polish_backup/<stamp>/supplement.aux
```

Pass `--supplement-mode linked-appendix` when the appendix shares labels with the main file;
the default with a supplement is `separate-self-contained`. Then run
`../stat-shared-references/scripts/latex_audit.py` for undefined references and citations.

**6. Independent review.** Two separate questions, under `../stat-shared-references/codex-protocol.md`
(pinned model, read-only):
- *Statement equivalence.* For each main-text result whose statement changed, send Codex the before
  and after statements (split parts together) with this prompt: "Are these two statements logically
  equivalent? Check hypotheses, quantifier order, constants and their dependence, probability mode,
  regime. Answer EQUIVALENT or NOT, naming the first difference." A NOT is reverted. If the change
  was meant as a correction, stop polishing that result: it needs the author's approval and
  `/proofcheck` before it is applied.
- *Proof preservation.* Every proof edit beyond layout, and every changed assumption, definition or
  auxiliary statement that feeds a proof, goes through `references/preservation-review.md`: one
  verdict per argument, PRESERVED or LOST. LOST reverts the transformation and its dependents.

An unavailable, failed, timed-out or inconclusive review leaves that work BLOCKED: no substitute
reviewer, no final PASS. A PRESERVED verdict never authorizes a semantic change.

**7. Final acceptance and report.** Every polish, in proportion to what changed, against the
original snapshot: compile both documents and rerun Step 5 with the fresh `.aux` files; rerun
`proof_index.py` on the final sources in the Step 1 mode (cycles included); reconcile the trace with
every removal, rename, split and relocation in the map; confirm citation evidence, review coverage
of the final versions, ledger approvals and required proofchecks; check the global length, and
reconcile any theory text moved across the counted boundary whether or not the checker flagged it;
check both PDFs and the affected pages; and search the active sources for retired labels, obsolete
passages and stale printed references. An edit corrected or reverted on the way reruns its checks
and reviews before acceptance. For an extensive interdependent polish, work in recoverable groups (one coherent
transformation with its consumers, then Steps 5 and 6, compiling before the `.aux`-based checks)
and keep one cumulative report.

Report the results touched (statement, proof, moved), the checker summary, the ledger rows added,
each review (passage, thread id, attempted falsification, verdict, resolution), BLOCKED items, and
every item routed to another skill.

## Stop conditions

- A gap-hiding phrase covers a step:
  - If the step is an established inference left unstated and closes in one display that you
    verify, replace the phrase with that display, send the proof through the preservation review,
    and list the result for `/proofcheck`.
  - If the argument is missing, needs more, or looks wrong, stop polishing that proof and route it
    to `/proofcheck`.
- The independent reviewer is unavailable: the work waiting on it is BLOCKED.
- A planned follow-through result needs a real proof: route it to `/proof-writer`.
- A clearer statement would need a different hypothesis: flag it for the author; never apply it.
