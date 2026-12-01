---
name: stat-theory-polish
description: Polish the readability of existing theorem statements and proofs in a statistics or ML-theory manuscript so they read the way an expert human writes for JASA, AoS, JRSS-B or Biometrika, without changing the mathematics. Statements open with their hypotheses and display the conclusion, one claim per main-text result. Proofs open with their strategy, run in paragraphs that each close one obligation, use lemmas for reusable steps, cite standard results by name instead of re-deriving them, separate the standard from the new, and never delete a step (relocate it). Also owns the formal-statement pass (equivalence-preserving formalization). Use when the user says "polish theorems", "polish proofs", "proof readability", "make the proofs read like a human wrote them", "理论可读性", "证明可读性", "润色定理", "润色证明", or after stat-paper-write drafts the theory section or supplement.
version: 1.0.0
author: stat-skills
allowed-tools: Bash(*), Read, Write, Edit, Grep, Glob, Agent, mcp__codex__codex, mcp__codex__codex-reply
---

# Theorem and Proof Readability Polish

Rewrites how theory reads, never what it says. The style rules live in one place: the sections
"Mathematical Register and Readability (Big Four)" and "Human proof structure" in
`../stat-shared-references/stat-theory-writing.md`. Read both before editing; this file is the
workflow and the guardrails.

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
- **Relocate, never delete.** A step leaving a proof moves to a lemma, the supplement or a
  citation. Every rename or relocation is recorded in `POLISH_MAP.json`.
- **Follow the register on citations** (`../stat-shared-references/proof-architecture-register.md`):
  - `IMPORT` (with its lock row): replace the re-derivation by the citation.
  - `REPROVE_ATTRIBUTED`: keep the proof at its recorded Location, with the credit sentence.
  - `NOT_SAME`: keep the local proof, and do not claim it is the known result.
  - `PENDING`: leave it unchanged.
  - With no register, keep the re-derivation, in the supplement if it is long, credited only as
    "a version of X".
- **No quotas.** Do not add a roadmap, lemma, stage, remark or corollary to a proof or statement
  that reads well without one.
- **No new gap-hiding phrases** ("clearly", "it is easy to see", "by standard arguments").
- **Keep the original label on the principal claim** when splitting a result.

## Run order

**0. Snapshot.** Copy every manuscript `.tex` file into `polish_backup/<YYYYMMDD-HHMM>/`,
keeping the directory layout, before the first edit.

**1. Index.** Run `proof_index.py` on the snapshot for the inventory and the proof attribution.
Pick the scope: by default every main-text result and its proof, then the supplement. Read
`PROOF_ARCHITECTURE.md` if it exists.

```powershell
uv run python "C:\Users\yguo12\.claude\skills\stat-shared-references\scripts\proof_index.py" --main main.tex --supplement supplement.tex --json-out audit/proof_index.json
```

**2. Statement pass, result by result.** Apply the register's statement rules and its per-theorem
micro-check (a)–(e). The common edits:
- Open with the hypotheses (`Under Assumptions~\ref{...},` or `Suppose that ... . Then`).
- Move definitions and motivation before the environment.
- Display the load-bearing conclusion, and display or label each substantive condition.
- Split a stack of separable claims: the principal claim keeps the label, and the rest go to a
  corollary, prose or the supplement.
- Add a one-to-three-sentence interpretation after the result only if none exists and it says
  something the statement does not.

Classify every edit as layout-only or semantic. For a semantic edit, apply the formal-statement
pass (`references/formal-statement-pass.md`).

**3. Proof pass, proof by proof.** Apply the register's "Full proofs" and "Human proof structure"
rules. The common edits:
- Open with the reduction or key idea in one sentence.
- Turn bullet lists and bare `Step k` labels into prose transitions, or into stages with semantic
  titles.
- One logical unit per display, and connectives that name the logical move.
- Extract a step into a lemma when two or more results use it or it carries its own idea. Follow
  `EXTRACT` rows when the register exists; otherwise propose `SI-` rows.
- Say which ingredients are standard and where the new step is.
- Make the last sentence return to the claimed conclusion.

Record every label change and every proof moved to a separate supplement in `POLISH_MAP.json`:

```json
{"renames": {"lem:old": "lem:new"}, "relocations": {"thm:main": "supplement:thm:main-S"}}
```

**4. Follow-through.** If the register has Main Results, every `INCLUDE` row must appear in the
manuscript at its Location label:
- A recovered known result or a link to prior work is a remark that cites through the lock.
- A corollary that follows in a few lines from its theorem gets that short proof here.
- Anything longer goes to `/proof-writer`.

**5. Check.** Resolve every FAIL, and decide every REVIEW before finishing:
- `statement_changed`: confirm the edit is layout-only, or attach a ledger row.
- `hypothesis_reference_changed`: attach a ledger row.
- `dependency_closure_lost`: confirm the dependency is now cited or obsolete, or restore it.
- `proof_coverage_uncertain`: give the proof an explicit title.

CANDIDATE findings are style signals; fix them where the rules agree.

```powershell
uv run python "C:\Users\yguo12\.claude\skills\stat-shared-references\scripts\theory_polish_check.py" --before-main polish_backup/<stamp>/main.tex --after-main main.tex --before-supplement polish_backup/<stamp>/supplement.tex --after-supplement supplement.tex --map POLISH_MAP.json --register PROOF_ARCHITECTURE.md
```

Pass `--supplement-mode linked-appendix` when the appendix shares labels with the main file;
the default with a supplement is `separate-self-contained`. Then run
`../stat-shared-references/scripts/latex_audit.py` for undefined references and citations.

**6. Equivalence check (main results).** For each main-text result whose statement changed,
send Codex the before and after statements, read-only, using this prompt: "Are these two
statements logically equivalent? Check hypotheses, quantifier order, constants and their
dependence, probability mode, regime. Answer EQUIVALENT or NOT, naming the first difference."
Codex also gets `../stat-shared-references/codex-protocol.md`. A NOT is reverted. If the change
was meant as a correction, stop polishing that result: it needs the author's approval and
`/proofcheck` before it is applied.

**7. Report.** List the results touched (statement, proof, moved), the checker summary, the
ledger rows added, and every item routed to another skill.

## Stop conditions

- A gap-hiding phrase covers a step:
  - If the step closes in one display that you verify, replace the phrase with that display and
    list the result for `/proofcheck`.
  - If the step needs more, or looks wrong, stop polishing that proof and route it to
    `/proofcheck`.
- A planned follow-through result needs a real proof: route it to `/proof-writer`.
- A clearer statement would need a different hypothesis: flag it for the author; never apply it.
