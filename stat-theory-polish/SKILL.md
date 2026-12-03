---
name: stat-theory-polish
description: Polish the readability of existing theorem statements and proofs in a statistics or ML-theory manuscript so they read the way an expert human writes for JASA, AoS, JRSS-B or Biometrika, without changing the mathematics and without making them longer: a polish never lengthens the theory text, and every supplement item must serve the main line. Statements open with their hypotheses and display the conclusion, one claim per main-text result. Proofs open with their first real move, run in paragraphs that each close one obligation, cite standard tools by name instead of re-proving them, reuse earlier displays instead of re-deriving, separate the standard from the new, close at the target display, and keep every proof obligation discharged. Also owns the formal-statement pass (equivalence-preserving formalization). Use when the user says "polish theorems", "polish proofs", "proof readability", "make the proofs read like a human wrote them", "理论可读性", "证明可读性", "润色定理", "润色证明", or after stat-paper-write drafts the theory section or supplement.
version: 1.0.0
author: stat-skills
allowed-tools: Bash(*), Read, Write, Edit, Grep, Glob, Agent, mcp__codex__codex, mcp__codex__codex-reply
---

# Theorem and Proof Readability Polish

Rewrites how theory reads, never what it says. The style rules live in one place: the sections
"Mathematical Register and Readability (Big Four)", "Human proof structure" and "Concise proofs"
in `../stat-shared-references/stat-theory-writing.md`. Read them before editing; this file is the
workflow and the guardrails. A polished paper is shorter, never longer.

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
- **Cite standard tools; follow the register for the rest**
  (`../stat-shared-references/proof-architecture-register.md`):
  - A standard tool in its canonical form (the whitelist in `proof-strategy.md`: Hoeffding,
    Bernstein, union bound, Borel–Cantelli, Cauchy–Schwarz, ...) is cited by name, and any
    re-proof of it is deleted.
  - Another known result follows its register row:
    - `IMPORT` (with its lock row): the citation replaces the derivation.
    - `REPROVE_ATTRIBUTED`: keep the proof at its Location, with credit.
    - `NOT_SAME`: keep the proof, and do not claim it is the known result.
    - `PENDING`: leave it unchanged.
  - With no register, keep a non-standard re-derivation as it is.
- **One main line.** The main-text results are the main line; never cut one, since removing a
  conclusion is the author's decision (list candidates in the report). Every appendix or
  supplement unit is used by a main-text result's proof. The main text points to the appendix or
  supplement at least once. A section with no main-line content (an extension, extra discussion)
  needs its own pointer, or it is cut. A cut side branch goes into the author's private notes, not
  the supplement.
- **No quotas.** Add a roadmap, lemma, stage, remark or corollary only when the reader needs it to
  follow the argument; each one is paid for out of the budget.
- **No new gap-hiding phrases** ("clearly", "it is easy to see", "by standard arguments").
  Routine algebra may read "a direct calculation gives" followed by the display, but only when
  the proof package holds the full calculation.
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
- Split a stack only when its parts are separable and splitting repeats no argument. The
  principal claim keeps the label, and each secondary claim becomes an immediate corollary or a
  one-sentence remark. Never drop one; if the main line does not need it, flag it for the author.
- Add an interpretation after a result only if none exists and it says what the statement cannot.

Classify every edit as layout-only or semantic. For a semantic edit, apply the formal-statement
pass (`references/formal-statement-pass.md`).

**3. Proof pass, proof by proof.** Apply "Full proofs", "Human proof structure" and "Concise
proofs". Cut first, then restructure:
- Cite standard tools; delete their re-proofs.
- A corollary or analogous result becomes one main-text sentence that supplies the inference, with
  no supplement unit.
- Reuse displays from earlier proofs instead of re-deriving them.
- Merge routine algebra into one display.
- Handle a symmetric case by naming the transformation and showing only the display that changes.
- Delete restatements in a linked appendix, appendix opening paragraphs, and narration of what is
  about to be shown.
- Turn bullet lists and bare `Step k` labels into prose transitions.
- One logical unit per display, with connectives that name the logical move.
- A strategy sentence only when the reduction is not obvious.
- Extract a lemma only when it saves repetition or isolates the new idea (follow `EXTRACT` rows; a
  one-line shared fact stays inline).
- Close at the target display. No recap.
- Compare with the observed numbers in "Concise proofs" (CFQY median: lemma proofs 15 lines, main
  proofs 37). They are guidance, not caps.

Record in `POLISH_MAP.json`:
- `renames`: every label change;
- `relocations`: every main result whose proof lives in a separate supplement;
- `replacements`: every auxiliary unit deleted in favour of a citation or another label (`by` is
  `label`, `citation` (a lock site) or `schema` (a whitelisted tool));
- `cuts`: every unused appendix or supplement unit cut as a side branch, with the reason;
- `splits`: every stack split into new corollaries, so the equivalence check compares them
  together.

```json
{"renames": {"lem:old": "lem:new"},
 "relocations": {"thm:main": "supplement:thm:main-S"},
 "replacements": {"lem:hoeffding": {"by": "schema", "target": "Hoeffding",
                                    "package_obligation": "PROOF_PACKAGE_thm1.md#O3"}},
 "cuts": {"lem:subg": "unused extension to sub-Gaussian noise"},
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
- `relocation_unverified`, `replacement_*`: fix the map entry or the citation.

CANDIDATE findings are style signals; fix them where the rules agree.

```powershell
uv run python "C:\Users\yguo12\.claude\skills\stat-shared-references\scripts\theory_polish_check.py" --before-main polish_backup/<stamp>/main.tex --after-main main.tex --before-supplement polish_backup/<stamp>/supplement.tex --after-supplement supplement.tex --map POLISH_MAP.json --register PROOF_ARCHITECTURE.md --lock papers/<project>/cited_results.lock.md --main-aux main.aux --supplement-aux supplement.aux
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
