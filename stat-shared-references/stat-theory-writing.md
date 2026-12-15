# Theory Writing Guide for Statistics Papers

Use this reference when writing or reviewing the theoretical components of a statistics paper: assumptions, theorem statements, proofs, rate comparisons, and minimax arguments. It is the one style standard for theory: stat-paper-write, proof-writer, proof-repair and stat-theory-polish all follow it, and a skill adds workflow, never a second style.

## When to Read

- Before drafting, repairing or polishing any theorem statement or proof
- Before writing the Problem Setup / Model section
- Before stating theorems and assumptions
- When organizing proofs between main body and supplement
- When writing rate comparison tables
- When drafting minimax lower bound arguments

## Assumption Organization

### Taxonomy of Assumptions

Statistics papers typically need these categories of assumptions:

**Model assumptions** — what is the data-generating process:
- Distribution family (Gaussian, sub-Gaussian, sub-exponential, bounded)
- Model structure (linear, additive, single-index, nonparametric)
- Noise structure (homoscedastic, heteroscedastic, dependent)

**Regularity conditions** — smoothness, boundedness, identifiability:
- Smoothness of unknown functions (Sobolev, Hölder, Besov)
- Eigenvalue conditions on design matrices (restricted eigenvalue, compatibility)
- Density bounds on covariates (bounded away from 0 and ∞)
- Identifiability conditions (injectivity, rank conditions)

**Structural conditions** — sparsity, dimension, sample size:
- Sparsity level: $s = o(n / \log p)$ or similar
- Dimension scaling: $p = O(n^\alpha)$ for some $\alpha$
- Minimum signal strength: $\min_{j \in S} |\beta_j| \geq \lambda$ (beta-min condition)
- Sample size requirements: $n \geq C \cdot s \log p$ or similar

### Assumption Presentation Rules

1. **Number assumptions consistently**: (A1), (A2), (A3) or (C1), (C2), (C3)
2. **Give each assumption a descriptive name**: \begin{assumption}[Sub-Gaussian noise]
3. **State before the first theorem that needs them**
4. **Separate model assumptions from technical conditions**: readers want to distinguish the statistical model from the proof machinery
5. **Discuss after stating**: which are standard, which are novel, which can be relaxed

### Standard Assumption Patterns

**Sub-Gaussian noise:**
```latex
\begin{assumption}[Sub-Gaussian noise]\label{ass:subgauss}
The noise variables $\varepsilon_1, \ldots, \varepsilon_n$ are independent,
mean-zero, and $\sigma$-sub-Gaussian: for all $t \in \mathbb{R}$,
$\mathbb{E}[\exp(t\varepsilon_i)] \leq \exp(\sigma^2 t^2 / 2)$.
\end{assumption}
```

**Restricted eigenvalue:**
```latex
\begin{assumption}[Restricted eigenvalue]\label{ass:RE}
The design matrix $\mathbf{X} \in \mathbb{R}^{n \times p}$ satisfies
the restricted eigenvalue condition $\mathrm{RE}(s_0, c_0)$: for all
$\boldsymbol{\delta} \in \mathbb{R}^p$ with
$\|\boldsymbol{\delta}_{S^c}\|_1 \leq c_0 \|\boldsymbol{\delta}_S\|_1$
for any $|S| \leq s_0$,
\[
  \frac{1}{n}\|\mathbf{X}\boldsymbol{\delta}\|_2^2
  \geq \kappa \|\boldsymbol{\delta}\|_2^2.
\]
\end{assumption}
```

**Sobolev smoothness:**
```latex
\begin{assumption}[Smoothness]\label{ass:smooth}
The regression function $f_0$ belongs to the Sobolev ball
$\mathcal{W}^{s,2}(L) = \{f \in L^2[0,1]^d :
\sum_{|\boldsymbol{\alpha}| \leq s}
\|D^{\boldsymbol{\alpha}} f\|_2 \leq L\}$
for some known smoothness $s > 0$ and radius $L > 0$.
\end{assumption}
```

## Theorem Statement Patterns

### Upper Bound (Estimation)

```latex
\begin{theorem}[Risk upper bound]\label{thm:upper}
Grant Assumptions~\ref{ass:subgauss}--\ref{ass:smooth}, and let
$\hat{f}_n$ be the estimator in~\eqref{eq:est} with
\[
  \lambda = \lambda_n \asymp (n / \log n)^{-s/(2s+d)}.
\]
Then, as $n \to \infty$,
\[
  \sup_{f_0 \in \mathcal{W}^{s,2}(L)}
  \mathbb{E}\bigl[\|\hat{f}_n - f_0\|_2^2\bigr]
  \leq C \Bigl(\frac{\log n}{n}\Bigr)^{2s/(2s+d)},
\]
where $C$ depends only on $s$, $d$, $L$, and $\sigma$.
\end{theorem}
```

The tuning condition sits on its own display line (a load-bearing rate condition), the
regime `as $n\to\infty$` immediately precedes the conclusion, and the conclusion is
displayed — so the eye lands on the two key formulas and the "Then" between them. See
"Statement layout for at-a-glance reading" for when to display a condition versus keep
it inline. Contrast the compact inline form, appropriate when the tuning choice is not
the point of the theorem:

```latex
\begin{theorem}[Risk upper bound]\label{thm:upper-compact}
Under Assumptions~\ref{ass:subgauss}--\ref{ass:smooth}, the estimator
$\hat{f}_n$ in~\eqref{eq:est} with $\lambda \asymp (n/\log n)^{-s/(2s+d)}$
satisfies, as $n \to \infty$,
\[
  \sup_{f_0 \in \mathcal{W}^{s,2}(L)}
  \mathbb{E}\bigl[\|\hat{f}_n - f_0\|_2^2\bigr]
  \leq C \Bigl(\frac{\log n}{n}\Bigr)^{2s/(2s+d)}.
\]
\end{theorem}
```

### Minimax Lower Bound

```latex
\begin{theorem}[Minimax lower bound]\label{thm:lower}
Under the model~\eqref{eq:model}, for all $n$ sufficiently large,
\[
  \inf_{\hat{f}} \sup_{f_0 \in \mathcal{W}^{s,2}(L)}
  \mathbb{E}\bigl[\|\hat{f} - f_0\|_2^2\bigr]
  \geq c \, n^{-2s/(2s+d)},
\]
where $c > 0$ depends only on $s$, $d$, $L$, and $\sigma$, and
the infimum is over all estimators $\hat{f}$ measurable with
respect to $(X_1, Y_1), \ldots, (X_n, Y_n)$.
\end{theorem}
```

### Asymptotic Normality

```latex
\begin{theorem}[Asymptotic normality]\label{thm:clt}
Under Assumptions~\ref{ass:model}--\ref{ass:moment},
as $n \to \infty$,
\[
  \sqrt{n}(\hat{\theta}_n - \theta_0)
  \xrightarrow{d}
  \mathcal{N}\bigl(0, \, I(\theta_0)^{-1}\bigr),
\]
where $I(\theta_0)$ is the Fisher information matrix at $\theta_0$.
\end{theorem}
```

### Uniform Convergence / Concentration

```latex
\begin{theorem}[Uniform concentration]\label{thm:concentration}
Under Assumption~\ref{ass:subgauss}, for any $\delta \in (0,1)$,
with probability at least $1 - \delta$,
\[
  \sup_{f \in \mathcal{F}}
  \bigl|\hat{R}_n(f) - R(f)\bigr|
  \leq C \left(
    \frac{\mathcal{R}_n(\mathcal{F})}{\sqrt{n}}
    + \sqrt{\frac{\log(1/\delta)}{n}}
  \right),
\]
where $\mathcal{R}_n(\mathcal{F})$ is the Rademacher complexity
of $\mathcal{F}$.
\end{theorem}
```

### Hypothesis Testing

```latex
\begin{theorem}[Power guarantee]\label{thm:power}
Under Assumptions~\ref{ass:null}--\ref{ass:alt}, the test
$\phi_n$ defined in~\eqref{eq:test} satisfies:
\begin{enumerate}[(i)]
\item (Size control) $\sup_{P \in \mathcal{P}_0}
  \mathbb{E}_P[\phi_n] \leq \alpha + o(1)$.
\item (Power) For any $P \in \mathcal{P}_1(\rho_n)$ with
  $\rho_n \geq C \sqrt{(\log p) / n}$,
  $\mathbb{E}_P[\phi_n] \to 1$ as $n \to \infty$.
\end{enumerate}
\end{theorem}
```

## Rate Comparison Tables

### Why They Matter

Reviewers expect to see how your rate compares with prior work. A comparison table is often the most efficient way to communicate this.

### Template

```latex
\begin{table}[t]
\centering
\caption{Comparison of estimation rates for $f_0 \in \mathcal{W}^{s,2}(L)$.
Our rate matches the minimax lower bound up to logarithmic factors
and holds under weaker noise assumptions than prior work.}
\label{tab:rates}
\begin{tabular}{lccc}
\toprule
Reference & Rate & Noise & Adaptive? \\
\midrule
\citet{stone1982} & $n^{-2s/(2s+d)}$ & Gaussian & No \\
\citet{donoho1998} & $n^{-2s/(2s+d)}$ & Gaussian & Yes \\
\citet{prior_work2020} & $(n/\log n)^{-2s/(2s+d)}$ & sub-Gaussian & No \\
\midrule
This paper & $(n/\log n)^{-2s/(2s+d)}$ & sub-exponential & Yes \\
\midrule
Minimax lower bound & $n^{-2s/(2s+d)}$ & — & — \\
\bottomrule
\end{tabular}
\end{table}
```

### What to Compare

- Convergence rate (exact expression)
- Noise/distribution assumptions
- Whether the method is adaptive (tuning-parameter-free)
- Whether the result is uniform or pointwise
- Computational complexity (if relevant)
- Whether constants are explicit

## Minimax Lower Bound Arguments

### Common Proof Techniques

1. **Fano's inequality**: for metric entropy / packing arguments
2. **Assouad's lemma**: for hypercube-based constructions
3. **Le Cam's method**: two-point testing, simplest to apply
4. **Fano-Assouad hybrid**: for structured problems

### Opening a Fano lower-bound proof

Cite the reduction with a locator, then make the construction; no list of conditions.

```latex
By Fano's inequality \citep[Lemma~3]{yu1997assouad}, it suffices to find
$f_1, \dots, f_M \in \mathcal{F}$ with $\|f_j - f_k\|_2 \ge \delta$ for $j \ne k$,
per-observation $\mathrm{KL}(P_{f_j} \,\|\, P_{f_k}) \le \beta$ for all $j, k$, and
$\log M \ge 2(n\beta + \log 2)$. A wavelet packing with
$\delta \asymp n^{-s/(2s+d)}$ satisfies all three.
```

## Proof Sketches in the Main Text

The exemplars in "Concise proofs" print no main-text sketch: CFQY points to the supplement
once, and Armillotta–Fokianos give one clause after each theorem. So the default is a pointer,
not a sketch. Write a sketch only when the key idea is new and the reader needs it to trust or
use the result; novelty alone is not enough. Then:
- one paragraph of ordinary prose after the result, not a `proof` environment (it is not the
  proof, and a proof index would attribute it as one);
- it names the decomposition and the one new ingredient, gives each standard step a clause, and
  ends with the pointer;
- no `Step k` labels and no list.

```latex
The proof of Theorem~\ref{thm:upper} splits the risk into a bias term, controlled by standard
approximation theory, and a variance term. The new ingredient is a chaining bound for the
variance that exploits [structural property]: with probability at least $1-n^{-2}$,
$V_n \lesssim (nh^d)^{-1}\log n$. Balancing the two terms with
$h \asymp (n/\log n)^{-1/(2s+d)}$ gives the rate; the proof is in Section S.2 of the Supplement.
```

## Mathematical Register and Readability (Big Four)

This section governs theorem statements and full proofs. It complements
`stat-style-discipline.md`; it does not relax the bans on bullet sprawl,
"Note that" openers, "is given by", em-dashes, over-signposting, or
rule-of-three padding. Readability at the Big Four is dense-but-navigable prose
carried by displays, never fragmentation into bullet lists or ML-conference
"Step 1 / Step 2" scaffolding.

**Prose density (diagnostic, not cap).** In theorem statements and proof bodies, long
uninterrupted prose is a warning sign rather than a formal violation. After roughly
four to six typeset lines of prose without a display, ask whether a load-bearing
relation should be displayed or whether a genuine logical break has arrived. Sentences
with more than two load-bearing inline relations should usually be rewritten or
displayed; symbol declarations, index restrictions, labels, and short qualifiers do not
count. This screen applies **only** to theorem/lemma/proposition statements and proof
bodies, not to ordinary exposition, remarks, introductions, motivation, discussion, or
related work, where Big Four paragraphs are legitimately longer flowing prose. Satisfy
it by **moving load-bearing mathematics into a display**, which resets the paragraph;
do not split a coherent proof paragraph merely to satisfy a line count, and do not chop
prose into one-sentence fragments, which would reintroduce the bulletized look this
section forbids.

### Statements

Define every symbol before the statement uses it. Refer to hypotheses by label,
as in `Under Assumptions~\ref{ass:model} and~\ref{ass:moment}`. Do not restate
registered assumptions inside the theorem unless no assumption registry exists
(see `assumptions-lock-protocol.md`).

Put the mathematical conclusion in a display when it is a rate, limiting law,
probability bound, optimization characterization, or nontrivial inequality.
Short qualitative consequences may remain inline.

Open the statement with its hypotheses (`Under Assumptions~\ref{...},` or
`Suppose that ... . Then`). Motivation, setup and definitions go before the
environment; interpretation goes after it.

Default to one reader-facing claim per numbered main-text result. Shared hypotheses
or a shared proof do not justify a multipart theorem. Permit `(i)`, `(ii)` only when
the parts form one logical characterization or case decomposition and separating
them would make either statement incomplete or misleading. Otherwise keep the
principal claim and put secondary consequences in an immediate corollary, in prose,
or in the supplement while drafting. When polishing an existing paper, a secondary
consequence moves only into an immediate corollary (a split in `stat-theory-polish`);
otherwise the statement stays as it is. Consistency plus asymptotic normality, and size plus power, are
usually separable, not automatic exceptions. When parts are kept, label them inside
the theorem and prove them by those labels.

### Statement layout for at-a-glance reading

Every theorem statement should let a reader see, in one glance, *under what* and
*what follows*. The mechanism is line breaks that put load-bearing mathematics on
its own display line — not a rigid two-block "hypothesis/conclusion" skeleton with
headers, which is over-structuring. Big Four statements are running prose in which
the eye lands on the displayed conclusion; readability comes from displaying the
right things, not from sectioning the statement.

**Single-flow form, not two-block.** The dominant Big Four shape is a lead clause
(hypotheses by label + regime) followed by the displayed conclusion:
`Under Assumptions~\ref{...}, as $n\to\infty$, [display].` Use the explicit
`Suppose that ... . Then ... .` If/Then skeleton when a theorem-specific condition
must be foregrounded; use the compact `Under Assumptions 1--3, [display]` when every
condition is registered. AoS/JASA T&M lean If/Then; Biometrika/JRSS-B lean compact.

**What goes on its own display line vs inline vs by-label.**

- **By-label** — any assumption registered in an Assumption/Condition environment.
  Do not restate registered assumptions in full. A short descriptive reminder or a
  central scalar regime may be repeated when a theorem needs to be readable in
  isolation; the label remains authoritative (see `assumptions-lock-protocol.md`).
- **Display (own line)** — theorem-specific *load-bearing* mathematics the reader
  needs to parse the conclusion: a rate/order condition (`\lambda_n \asymp \cdots`,
  `nh^d \to \infty`), a signal-strength / separation condition
  (`\rho_n \ge C\sqrt{(\log p)/n}`), a tuning choice the rate depends on, or a
  moment/bandwidth condition that sizes the result. Display the conclusion when it is
  a rate, limiting law, probability statement, optimization characterization,
  nontrivial inequality, or another formula the reader must inspect; a short
  qualitative, existence/uniqueness, identifiability, measurability, invariance, or
  structural conclusion may remain inline.
- **Inline** — scoping qualifiers that carry no load: `\delta \in (0,1)`,
  `n \ge 1`, fixed-constant declarations, and pointers to earlier-defined objects
  (`the estimator $\hat f_n$ in~\eqref{eq:est}`, `the test $\phi_n$`).

Operational test: if a reader needs the condition to understand *what the
conclusion says or how strong it is*, display it; if it only scopes the statement,
inline it. Aim for no more than one or two displayed condition blocks before the
conclusion. If several conditions are bulky, reused across theorems, or independently
interpretable, move them into a labeled Condition environment immediately before the
theorem — that cluster of labeled, individually displayed conditions is the primary
at-a-glance mechanism, and it keeps the theorem itself compact. If they are a one-off
theorem-specific regime, a compact aligned display inside the theorem is acceptable.

**Supporting conventions.** Define the estimator / test in the text (as a numbered
equation) *before* the theorem and reference it by label; do not define it inside
the statement. Put the regime clause (`as $n\to\infty$`, `for $n$ sufficiently
large`, `with probability at least $1-\delta$`) immediately before the conclusion
display. For a compound result, write `Then the following hold:` and give each part
as a labeled, displayed `(i)`/`(ii)` line.

**Per-theorem readability micro-check** (run theorem by theorem): (a) is every
load-bearing mathematical conclusion displayed, or is the conclusion short enough to
remain inline? (b) is every substantive condition either displayed or
by-label, with none buried inline? (c) could a reader restate the hypotheses and
the conclusion after a single glance? (d) are multi-part results labeled `(i)`/`(ii)`?
(e) is every symbol defined before the statement uses it? A "no" on (a) or (b)
means re-lay-out the statement.

Venue calibration: AoS and JASA T&M tolerate a lead clause carrying one or two
displayed conditions; JRSS-B is moderate; Biometrika is the most compact but still
displays a load-bearing conclusion and any substantive rate/signal condition.
Displaying a theorem-specific load-bearing condition on its own line is standard at
all four — it is dumping *registered* assumptions back into the theorem in full that
is non-standard.

### Full proofs

Full proofs are written in paragraphs, not bullets. Dense Big Four prose is
acceptable when each paragraph has one logical role and algebra is carried by
displays. A paragraph is drifting toward a **wall of text** — consider splitting it or
displaying the math — if any of these fire: it closes more than one proof obligation;
it runs past about four to six lines of prose without a display; it packs more than
roughly two load-bearing inline relations into a sentence (display the math instead);
it contains two consecutive sentences that each carry multiple mathematical relations;
or it leaves no stable display, lemma, or equation reference for the bound it claims.
The line and inline-formula counts are diagnostics, not caps — do not split a coherent
proof paragraph merely to satisfy a count.

Open with the first mathematical move ("Concise proofs"). When the reduction is not
obvious, that move is one sentence fixing it: `It suffices to prove
\eqref{eq:linear} and \eqref{eq:remainder}.` Do not restate the theorem inside
its proof.

Use a display for every nontrivial algebraic, probabilistic, or asymptotic
transition the reader may need to inspect; do not bury a multi-line derivation
inside prose. Connect displays with short prose giving the reason: `by
Cauchy--Schwarz`, `by Lemma~\ref{lem:entropy}`, or `combining \eqref{eq:bias}
and \eqref{eq:variance}`.

**At a glance for proofs, too.** A proof is read the way a statement is: the reader
should be able to skim the displayed formulas and the short connectives between them
and recover the reasoning skeleton without parsing every sentence. So the key steps
go on their own display lines (line breaks highlight the mathematics that carries the
argument), and each connective must name the logical move that links one display to
the next — `it suffices to bound`, `hence`, `by \eqref{eq:bias}`, `on the event
$\mathcal{E}_n$`, `combining the two bounds`. Displays carry the *what*; connectives
carry the *why*. If a reader scanning only the displays and their one-line
justifications cannot follow the logic, the reasoning is buried in prose — pull the
load-bearing step into a display and make the connective explicit.

Use **one logical unit per display**, not one microscopic inference per display.
A single `align`/`aligned` display may chain primitive transformations while the
object, event, norm, and proof tool stay fixed. Start a new display when the
argument changes object, changes probability mode or norm, moves from an event to
an unconditional statement, invokes a new theorem or lemma, begins a case, or
closes a named obligation.

Number only displays referred to later or that close a named obligation. Use
`\label`/`\eqref`; never type equation numbers manually. In an `align` chain,
number only the line that will be cited and `\notag` the rest. Use `equation` for
one numbered display, `equation`+`aligned` for one numbered multi-line
derivation, `align` when several lines need separate numbers, and `\[...\]` /
`align*` for local unnumbered algebra. Never `eqnarray`.

Break long proofs by **logical stage**, not cosmetic de-blocking. Prefer prose
transitions (`We first control the empirical term`; `It remains to remove the
localization`) over `Step 1` labels. Numbered stages are acceptable only for
genuinely long multi-stage proofs, and they must carry semantic titles, not
generic labels. Venue calibration: AoS and technical supplements tolerate staged
proofs; JRSS-B tolerates restrained staging; JASA T&M prefers compact prose with
staged appendices acceptable; Biometrika is strictest — prefer prose transitions
or appendix subsectioning.

Displayed mathematics is part of the sentence: punctuate it (comma or period at
the end where grammar requires), and use a colon before a display only when the
preceding clause grammatically announces it. Use a `where` clause after a display
only for local definitions or constant dependence; if it would hold assumptions,
several definitions, or a full sentence, define those objects before the display.

Capitalize numbered formal objects in cross-references (`Theorem~\ref{thm:main}`,
`Lemma~\ref{lem:linear}`, `Assumption~\ref{ass:tail}`), lowercase for generic
references (`the next lemma`, `the display above`), and `\eqref{...}` for
equations. Let the venue class handle the proof environment: `\begin{proof}`,
`Proof of Theorem~\ref{thm:main}` only when separated from the statement,
`\qedhere` only when the proof ends in a display, and never a second manual QED
marker. Keep prose words out of displays; put explanations in the surrounding
prose; `\,` for standard thin spacing, `\quad` for short side conditions, `\;`
sparingly and never as padding.

### Human proof structure

Human-written and AI-written proofs differ in structure, not only in wording
(arXiv 2611.08412). Human papers cite outside results, build lemmas that several
results share, and keep the line from assumptions to main result short. AI-written papers
re-derive everything inline and send intermediate steps straight into the main result. Apply each point below only
where it fits the proof; none is a quota.

- **First move first.** A proof opens with its first mathematical move. For a nontrivial
  reduction that move is one sentence stating it, which may name the stages of a long proof
  ("It suffices to prove (a), (b) and (c)"); never a roadmap paragraph.
- **Organize by obligation.** Each paragraph or semantic stage closes one thing: an event, a
  bound, a case. Do not stage a proof merely because it is long.
- **Lemmas only where they pay.** Extract a step when it saves repetition or isolates the new
  idea. A one-line shared fact stays inline. Do not turn every proof into a lemma chain.
- **Cite, do not re-derive.** Invoke a standard tool by name, in its canonical form, with a
  precise citation whose hypotheses are checked at the use point; never re-prove it. Re-prove a
  published result only when the paper needs a variant the source cannot supply.
- **Separate standard from new.** Say which ingredients are standard and where the new step is,
  so a reader knows where to slow down.
- **Close everything explicitly.** Cases, constants, the good event and its probability, and the
  final sentence returning to the claimed conclusion.
- **Keep every obligation.** A polish may shorten a proof, but every proof obligation stays
  discharged: by a lemma, a citation, or text moved to the supplement.

### Concise proofs

Measured on three published papers, all read in full: Chang–Fang–Qiao–Yao (JASA 2025, the
author's style model), Armillotta–Fokianos (AoS 2023) and Yu–Chen (JRSS-B 2021). Concision there
comes from structure and style, never from less mathematics. Observed in CFQY, in
line-equivalents:
- auxiliary-lemma proofs have a median of 15 lines (range 4–42);
- main proofs have a median of 37 lines;
- the proofs total about 0.5 of the main body.

These are guidance, not caps: a genuinely new core runs longer (AF's longest main proof is 82
lines, Yu–Chen's 277; Yu–Chen's proofs total 1.36 of its body).

- **Open with the first mathematical move**: a definition used throughout, a recalled equation
  number, or dismissal of the trivial regime in one clause. Never restate the theorem in a linked
  appendix, and never open with a roadmap or an overview.
- **Close at the target display**, or with one formulaic sentence. No recap of what was shown.
- **Inherit by reference.** A later result takes an earlier theorem's conditions by reference,
  and a corollary can state its conclusion as "the conclusion of Theorem 2 holds".
- **A corollary or analogous result costs one main-text sentence** that supplies the inference:
  the substitution or symmetry, and why it applies. Write it only after checking that the result
  carries over: the hypotheses hold at the substituted point, a pointwise statement is uniform
  where a data-dependent index enters, the symmetry maps the hypotheses to themselves, and the
  probability accounting survives (a union bound over cases, a simultaneous event). Put the
  sentence in a `proof` environment when the result needs one; it then gets no supplement unit.
  When one of the checks needs an argument, the result keeps a complete proof.
- **Compress before moving.** Remove redundancy where it stands, then move what remains. Fewer
  formal results is a goal of its own ("Fewer formal results"); it does not replace the length
  rule, and a move is neither. Merge results only when the combined argument reads more clearly and
  keeps each consequence its consumers use.
- **Reuse displays across proofs** when their hypotheses and scope carry over: start from
  equation (S.3) of an earlier proof instead of re-deriving it. A short repetition is fine when it
  reads better.
- **Symmetric case**: do one case, give one sentence naming the symmetry (replace $Z_i$ by $-Z_i$)
  once you have checked that it maps the hypotheses to themselves, and show only the display that
  changes.
- **Repeated work**: bound one representative entry or term and say the rest follow the same way,
  when the bound is uniform over the entries. A simultaneous statement over all of them still
  needs its step (a union bound or a maximal inequality), written where it enters.
- **Decompose, then bound all the terms in one display**, justified together in one sentence that
  names the inputs.
- **Declare generic constants once.** No constant bookkeeping.
- **Routine algebra**: "a direct calculation gives" followed by the result display, and only when
  the full calculation is in the verified proof package. Still name any decisive identity or
  condition. Vague "clearly" or "it is easy to see" stay banned.
- **Standard tools**: state or cite the canonical form with an exact locator, checked through the
  lock; never re-prove it. Elementary inequalities (Cauchy–Schwarz, Hölder, Jensen, Taylor,
  continuous mapping) are only named. Re-prove a published result only when the paper needs a
  variant that no source supplies, such as one in the paper's own norms.

### Fewer formal results

Reach the main theory with few formal results. In an appendix or supplement each lemma, proposition
or corollary earns its place:
- **Keep** one that more than one proof uses, that isolates a distinct or new idea, that separates
  cases or hypotheses, or that makes the main proof easier to follow. An `EXTRACT` row in the
  register stays.
- **Fold** one that a single proof uses, by default, when its argument fits there naturally: the
  claim becomes a sentence or a display of that proof.
- The ways down, in order: cite a standard tool; cut a side branch; merge results with one argument;
  fold. No count is prescribed. In an existing paper, a cut removes an unused derivation or a stated
  conclusion the author agreed to remove, and results merge only as a fold or a replacement
  (`stat-theory-polish`).
- Moving a lemma to the main text, relabelling it as a remark, gluing unrelated claims into one
  statement, or dropping a label reduces nothing.

### Supplement layout

This section, "The supplement assumes the main text" and "One main line" are the
reference for what a supplement holds and in what order; the planning and drafting skills point
here. The order serves a reader who wants the main proofs first:
1. **Open with the first proof.** A shared convention comes before it only when several proofs need
   it and the main text lacks it. A long supplement may add a short guide to where each main result
   is proved.
2. **Main proofs**, in main-text order where the dependencies allow.
3. **Auxiliary arguments after them**, shared ones grouped. When the reader needs one earlier to
   follow a main proof, state it there concisely and defer its proof, or state the exact consequence
   used with a forward reference.
4. Extra simulations, data analysis and announced extensions follow. In an application paper, data
   and preprocessing details that the proofs use may come before them, in dependency order.

No section title is prescribed. CFQY is a model for proof length, not for this order: it puts its
notation and auxiliary statements first.

### The supplement assumes the main text

A separate supplement is an independent file, not a document for an independent reader: it compiles
alone, and its reader has read the paper. A linked appendix follows the same rules with `\ref`.
- **No standing setup.** Do not open with a section that rebuilds notation, models, estimators or
  assumptions. Point to the main text ("Assumption 2 of the main paper", "the estimator in (2.3) of
  the main paper"), and define a new object inside the proof where it is first needed.
- **A derivation is not notation.** An expansion, identity or bound derived in a setup passage moves
  to the proof step that uses it, or goes if the main text has it. If several proofs use it, keep it
  where each can cite it: a numbered display or a shared result.
- **No restatement by default.** Title the proof with the result's type and its compiled number
  ("Proof of Theorem 1 of the main paper", "Proof of Proposition 2 of the main paper"; in a linked
  appendix, `Proof of Theorem~\ref{...}`) and make the first mathematical move. Restate a statement only when the venue requires it. When the supplement
  proves a different form, state the difference and show how it gives the published result.
- **Introduce locally.** Bring in each symbol at the step that needs it, and give the reason for
  each non-obvious step there.
- **Keep the force of what is removed.** A setup sentence can carry a quantifier, a dependence on
  $n$, a convention, an ambient space, a simultaneous event or an exclusion ("no closedness is
  assumed"). A pointer must name the same object under the same hypotheses. Before moving or deleting
  a shared fact, trace every proof that uses it.

A proof still never uses sampling or asymptotic machinery it does not need.

### One main line

The main-text results are the main line, and everything in an appendix or supplement serves it.
- Each appendix or supplement unit is used by the proof of a main-text result, directly or through
  other units, or is cited in the main text at the point of use.
- The main text points to the proofs once ("All proofs are in the Supplementary Material") or
  with one clause after each theorem ("The proof of Theorem~\ref{thm:rate} is in
  Appendix~\ref{app:proofs}"). A pointer that names a section must name the one holding the proof;
  a proof titled "Proof sketch" or "Outline" does not count as the proof. A section holding nothing
  the main line uses (an extension, a literature comparison, extra simulations) needs its own
  pointer by section number and sits after the proofs.
- While drafting, a side result the main line does not need is left out. It goes into the author's
  private notes, not the supplement. In an existing paper, removing a stated conclusion, in the main
  text or the supplement, is the author's decision; an unused derivation is cut freely.
- No quotas: a lemma, stage, remark, corollary or sketch appears only when the reader needs it.

`scripts/theory_polish_check.py` checks this. A draft is checked alone
(`--after-main main.tex --after-supplement supplement.tex`, or `--after-main` alone when the main
file includes the appendix by `\input`, plus `--map` with `relocations` for a
separate supplement, and the compiled `--main-aux`, which lets a proof titled "Proof of Theorem 1 of
the main paper" be credited to that theorem); a polish is checked against its snapshot
(`/stat-theory-polish`). An unused unit, or an unpointed section with a printed number, is a FAIL.

## Remark Patterns

Write no remark by default. Commentary after a result earns its place only when it says what
the statement cannot; in CFQY it runs one to three sentences of plain prose. An extension is one
sentence in the Discussion unless the author wants it developed, and then it is an announced
section after the proofs ("One main line"). When a remark does earn its place, the common types
are:

### Rate Optimality Remark
```latex
\begin{remark}[Optimality]
Comparing Theorems~\ref{thm:upper} and~\ref{thm:lower}, the
estimator $\hat{f}_n$ is minimax rate-optimal up to a
$(\log n)^{s/(2s+d)}$ factor. Whether this logarithmic factor
is necessary remains an open question.
\end{remark}
```

### Assumption Discussion Remark
```latex
\begin{remark}[On Assumption~\ref{ass:subgauss}]
The sub-Gaussian condition can be relaxed to polynomial tails
$\mathbb{E}[|\varepsilon|^q] < \infty$ for $q > 4$ at the cost
of a slower rate; see Section S.4 of the Supplement. The
Gaussian assumption in \citet{prior_work} is strictly stronger.
\end{remark}
```

### Connection to Prior Work
```latex
\begin{remark}[Comparison with \citet{prior_work}]
When specialized to the Gaussian case ($\sigma$-sub-Gaussian with
$\psi_2$ norm), our bound recovers the rate of \citet{prior_work}
as a special case. The improvement lies in the relaxation from
sub-Gaussian to sub-exponential noise.
\end{remark}
```

## Corollary Patterns

A corollary appears only when the main line uses it (a follow-through `INCLUDE` row in
`proof-architecture-register.md`). Its proof is one main-text sentence that supplies the inference,
with no supplement unit, once the checks in "Concise proofs" hold (substitution, symmetry,
uniformity, probability accounting); otherwise it keeps a complete proof. The one-sentence form:

```latex
\begin{corollary}\label{cor:half}
Under the conditions of Theorem~\ref{thm:upper}, if $s > d/2$, then
\[
  \sup_{f_0 \in \mathcal{W}^{s,2}(L)} \mathbb{E}\bigl[\|\hat{f}_n - f_0\|_2^2\bigr] = o(n^{-1/2}).
\]
\end{corollary}
\begin{proof}
If $s > d/2$, then $2s/(2s+d) > 1/2$, so the bound of Theorem~\ref{thm:upper} is $o(n^{-1/2})$.
\end{proof}
```

## LaTeX Theorem Environments

### Recommended Setup for Statistics Papers

```latex
\usepackage{amsthm}

\newtheorem{theorem}{Theorem}[section]
\newtheorem{proposition}[theorem]{Proposition}
\newtheorem{lemma}[theorem]{Lemma}
\newtheorem{corollary}[theorem]{Corollary}

\theoremstyle{definition}
\newtheorem{definition}[theorem]{Definition}
\newtheorem{assumption}{Assumption}  % separate counter
\newtheorem{example}[theorem]{Example}
\newtheorem{condition}{Condition}

\theoremstyle{remark}
\newtheorem{remark}[theorem]{Remark}

% For Assumptions with labels like (A1), (A2):
% \renewcommand{\theassumption}{A\arabic{assumption}}
```

## Common Theory-Writing Pitfalls

| Pitfall | Fix |
|---------|-----|
| Theorem stated without referencing assumptions | "Grant Assumptions (A1)-(A3)" in the preamble |
| Rate has implicit constants but claims optimality | State what constants depend on; discuss tightness |
| "By standard arguments" for a non-standard step | Either give the argument or cite a precise reference (theorem number) |
| Lower bound proved for a different function class | Ensure upper and lower bounds match the same class |
| Adaptive result claimed but tuning depends on unknowns | Specify what the tuning parameter depends on |
| Proof uses an assumption not listed | Add the assumption or weaken the proof to avoid it |
| "The proof is similar to [ref]" for a novel setting | Explain what changes and why the argument still works |
| A proof sketch after every theorem | A pointer to the proof; a sketch only for a new idea ("Proof Sketches in the Main Text") |
| A supplement lemma or section the main line never uses | Cut it to private notes, or make the main line use it and point to it ("One main line") |

## Formalizing Statements (the formal-statement-pass mode)

`stat-theory-polish`'s `--formal-statement-pass` mode rewrites assumptions, definitions, theorem and lemma statements, and displayed conditions into more formal, more conventional, equivalence-preserving forms aligned with the target venue's published register. The governing protocol is `equivalence-ledger-protocol.md` (shipped by `stat-theory-skills`, installed beside this file in `~/.claude/skills/stat-shared-references/`). This section is the statement-pattern reference the mode draws from. **Read the protocol's standing refusal condition first**: never formalize to increase apparent depth; precision over notational sophistication.

### Precision-increasing formalization patterns (apply)

These resolve a referee-checkable ambiguity. Each "before" leaves a question the "after" answers.

| Vague / informal | Formalized | Ambiguity resolved |
|---|---|---|
| "$p$ is large" | "$\log p / n \to 0$ as $n \to \infty$" | with respect to what limit |
| "the estimator is consistent" | "$\hat\theta_n \to \theta_0$ in probability as $n \to \infty$" | probability mode + limit |
| "uniformly good over the class" | "$\sup_{f \in \mathcal{F}} \mathbb{E}\,\ell(\hat f, f) \le C r_n$" | uniform over which class, in which loss |
| "the error is small" | "$\|\hat\theta_n - \theta_0\|_2 = O_P(n^{-1/2})$" | in which norm, what stochastic order |
| "holds with high probability" | "with probability at least $1 - 2 p^{-c}$ for a constant $c > 0$" | what probability level, in what regime |
| "the design is regular" | (only if the author confirms the intended condition) "$\lambda_{\min}(n^{-1} X^\top X) \ge \kappa > 0$" | which regularity, uniform or per-$n$ — SEMANTIC, ledger it |

The last row is the cautionary one: it is a semantic rewrite (touches conditioning / constants / uniformity) and must go through the per-atomic-claim gate with an equivalence-ledger row, not applied silently. "Regular" might mean only per-$n$ invertibility, not a uniform lower bound.

### Decoration patterns (refuse or flag)

These raise the reading barrier without resolving any ambiguity.

| Decoration | Why it is theater | What to do |
|---|---|---|
| Measure-theoretic dress on an elementary i.i.d. argument | The probability space is never used beyond the elementary statement | Keep the elementary statement |
| Operator notation for a scalar quantity | The "operator" acts on a one-dimensional space | Use the scalar |
| Empirical-process language ($\mathbb{G}_n$, Donsker) for a plain sample mean | The process structure is never exploited | Use the sample mean |
| Introducing a function space the paper never revisits | Fails the use-test | Withdraw the space |
| Bourbaki-style maximal generality with no downstream payoff | Generality is not used by any theorem | State the case actually proved |

### Notation formalism: legitimate only when the object lives in the structure

Introducing operators, function spaces, measure-theoretic objects, or processes is legitimate only when the object already lives in that structure AND is used downstream (use-test): stochastic-process convergence, operator norms, function classes, empirical measures, RKHS objects, semiparametric tangent spaces. Otherwise it is decoration.

### Venue formalism register

Target the venue's actual register, not maximum formalism.

| Venue | Register |
|---|---|
| AoS / Bernoulli / EJS | High formalism native; measure-theoretic and empirical-process language expected when the object is used |
| JRSS-B | Middle; formal where precision demands, not gratuitously heavy |
| Biometrika | Concise and readable; excess formalism penalized; compact assumptions with verbal interpretation |
| JASA T&M | Compact assumptions plus verbal interpretation; formalism for precision, not display |
| JASA ACS / AOAS | Application-facing; formalism that hurts readability is wrong |
| Biostatistics / JCGS | Readable; formalism subordinate to the applied narrative |

### Cross-reference drift after a formalization

Rewriting a labeled object (an assumption's name, number, or verbal handle) silently breaks later references: "the boundedness condition", "the compatibility condition", "Assumption 3(ii)" in prose and proofs. After any such rewrite, audit every downstream reference and update or flag it. Reuse `stat-notation-audit.md`. This is the most common first-pass failure of the formal-statement pass.
