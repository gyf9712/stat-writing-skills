# Preservation Review (proof edits)

Step 6 of `stat-theory-polish`. The checker confirms that labels, proofs and references survived;
it cannot see a lost case, a dropped hypothesis or a consumer that now cites nothing. This review
is the independent check that every mathematical obligation the original argument discharged is
still discharged after the polish. It runs under `../../stat-shared-references/codex-protocol.md`:
pinned reviewer, read-only, never substituted.

## When it runs

A proof edit beyond layout:
- an argument removed, replaced by a citation, schema or label, or merged with another;
- cases or repeated arguments compressed ("the other case is symmetric", "the rest follow the
  same way");
- a lemma folded into the proof that used it;
- a shared setup sentence removed or moved that carried a hypothesis, a derived fact or a convention,
  or a restated copy dropped whose hypotheses were worded differently;
- a citation or an imported hypothesis changed;
- the reasoning between displays changed;
- a move that changes the assumptions, notation or conditioning available at the use point.

Also any changed assumption, definition, supporting display or auxiliary statement that feeds a
reviewed argument, even when that proof's text is unchanged. Pure formatting and a move that keeps
the context need no review. The statement-equivalence question of Step 6 is separate: a changed
auxiliary statement, assumption or definition also goes through it, because preserving its
consumers does not show that the statement itself kept its strength.

## The packet

For each argument under review:
- the original and the revised claim, each with its assumptions and the definitions it uses, in
  their before and after form;
- the original and the revised argument;
- the proof-package obligation that keeps a removed derivation;
- the passages of every affected consumer, and the trace rows from Step 1;
- for an external result that was changed or carries weight: its statement or a verified extract,
  not only the lock row. A graduate-core schema: the form invoked and its local applicability. An
  elementary inequality: the objects and conditions it is applied to.

For a fold, the packet is:
- the original statement and proof of the folded result, with its hypotheses;
- every application of it in the host, repeated ones included;
- the revised passage that now supplies each consequence used;
- the host's proof before and after.

A chain (`D` into `L` into `T`) is one connected packet, with a verdict for each absorbed argument and
one for the final argument of `T`. If the folded result was stronger than its use, say what is no longer
stated. Giving up that strength is the author's decision: the fold waits for explicit approval,
whatever the verdict.

Reuse evidence for anything that did not change; an unchanged bibliography is not re-audited.

## Grouping

One fresh thread per independent change, or per small group of directly connected changes (a
removed lemma and its consumers). Never one thread per section: a section can hold unrelated
arguments, and one dependency can cross sections. Continue a thread only to resolve its own
finding (the anchoring rule in `codex-protocol.md`).

## Prompt core

> Compare the original and revised argument, with its assumptions, source evidence and affected
> uses. First list, from the original alone, every obligation it discharged: cases, events and
> their probabilities, bounds, constants and their dependence, uniformity, regime, conditioning,
> and each consequence a consumer uses. Then try to find a case, hypothesis, bound or downstream
> inference that no longer follows from the revised text. Check that necessary conditions stay
> necessary, sufficient ones sufficient, and proved claims proved rather than empirical. For each
> argument answer PRESERVED, naming where each material obligation is now discharged, or LOST,
> naming the first failure. Name any missing evidence.

One verdict per argument, each with the falsification it attempted. A batch answer that stops at
the first LOST certifies nothing else. A packet missing material evidence is incomplete: the
reviewer says so, and the verdict counts as inconclusive until the evidence is supplied.

## Outcomes

- **PRESERVED**: record it in the report (passage, thread id, attempted falsification, verdict).
- **LOST**: revert the transformation and the edits that depend on it, then rerun their checks and
  reviews. If the original itself has the gap, stop polishing that proof and route it to
  `/proofcheck`.
- **Unavailable, failed, timed out or inconclusive**: BLOCKED. No other model stands in, and the
  polish gets no final PASS while the item is open.
- A PRESERVED verdict never authorizes a semantic change; the ledger and the author's per-claim
  approval still govern (`../../stat-shared-references/equivalence-ledger-protocol.md`).
- A later change to an assumption, a source statement, a shared argument or a consumer reopens the
  verdicts that relied on it.

## Scenario checklist

Walk these once whenever this workflow or its prompts change; each must end as stated.

| Scenario | Expected end |
|---|---|
| The reviewer cannot be reached, or the call fails or times out | That item BLOCKED; no other model; no final PASS |
| The reviewer answers without a verdict, or flags missing evidence | Inconclusive: supply the evidence and rerun, else BLOCKED |
| A shared lemma changes after its consumers were PRESERVED | Those verdicts reopen and the consumers are reviewed again |
| PRESERVED on an edit that is semantic, with the ledger row unapproved | The original text stays until the author approves the row |
| A lemma uniform in $t$ is folded at one fixed $t$, and the host later takes a supremum | LOST |
| A lemma applied twice is folded at its first use only | LOST for the second application |
| LOST on one argument in a group | That transformation and its dependents revert; the other verdicts stand on their own |
