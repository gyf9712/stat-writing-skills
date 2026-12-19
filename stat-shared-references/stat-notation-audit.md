# Notation, Abbreviation and Terminology Audit for Statistics Papers

Use this reference when finalizing the notation in a Big Four submission. Undefined notation and homemade acronyms are among the most common minor-concern items in Big Four referee reports, and the easiest to fix before submission. Biometrika is especially hostile to method acronyms; AoS and JRSS-B share the discipline; JASA is somewhat looser but still expects standard notation.

## When to Read

- Before the final compile of any Big Four submission
- When the manuscript has been written by multiple coauthors and notation has drifted
- When the main paper and the supplement have been written at different times
- During `stat-polishing` if the user reports that the paper uses inconsistent symbols
- When a pass introduces, keeps or renames a named concept (Layer 3)
- During `stat-paper-write` if the math is being introduced for the first time and the notation choices have not been audited

## Three Audits

The audit has three layers. Layer 3 runs before edits are planned; Layers 1 and 2 run before the final compile.

### Layer 1: every symbol defined on first use

For every symbol that carries meaning in the paper, the first use must be a definition or an explicit reference to a definition. The audit produces a list of every symbol, the location of its first use, the definition or the reference, and a status (`DEFINED`, `DEFINED LATER`, `UNDEFINED`).

The list is the artifact; reviewers do not see it, but the author uses it to catch every drifted symbol.

### Layer 2: abbreviations and acronyms

Statistics journals accept a small set of standard acronyms (MLE, MCMC, GLM, MSE, OLS, IID, RV, CDF, PDF, KL, ROC, AUC, MAR, MNAR, NPMLE, EM, EE, GEE, ARMA, MA, AR, RKHS, SVD, PCA, ICA, NMF, ANOVA, MANOVA, FDR, FWER). Anything outside this set, and especially method names invented for the paper, should be examined.

Biometrika's house style discourages new method acronyms. AoS, JRSS-B, and JASA are slightly more lenient but still treat method acronyms as a presentation choice, not a default. Application journals (AOAS, Biostatistics) tolerate domain acronyms when they are the standard term in the field.

### Layer 3: terminology

Read for meaning. List the named concepts in the material in scope, with their variants: objects,
conditions, quantities, effects, methods, stages and codes, in prose, statements, figures, captions
and supplement. Include familiar words whose technical sense matters.

For each name ask:

1. Does the relevant statistical or applied literature use the full name in this sense? Check
   compounds such as "X simulation" and "X submodel" as a whole. Does the manuscript use the name
   consistently?
2. Would an established equivalent or a plain description serve better?

**Evidence.** Start with the nearest sources already read, usually the paper's own core references.
Open them, and search for further ones, for every topic-specific name, starting with those in the title,
abstract and main results and those you propose to replace. Generic statistical vocabulary needs a
source only when its use here is in doubt. A statement about field usage gives the source, the
location and the meaning observed there. One occurrence establishes usage in that source, not
consensus. Never cite usage from memory, and never infer coinage from a failed search. When evidence
is unavailable or usage varies, say so.

**Choice.** Prefer an established equivalent; keep the manuscript's wording when it is equally
suitable. Otherwise describe the object plainly. Give a genuinely new object a short descriptive name
only when repeated use warrants it, and define it at first use. Flag unnecessary metaphors, opaque
shorthand and invented stage codes. Prefer a plain description when it conveys the same meaning more
clearly, even if field usage is unconfirmed. Keep useful numbering, established domain codes and
distinctions between related objects. Treat calibration-table replacements as suggestions subject to
mathematical equivalence.

**Report** in the calling skill's existing output.

- Findings give the location, wording, reason with evidence, and proposed wording or question.
- For drafting and polishing, include one coverage line listing the retained topic-specific names,
  each with a source and locator, "new in this paper, defined at [location]", or "usage not
  confirmed", with what was searched or why no search was possible. Leave generic vocabulary out.
  Group names that share evidence. If there are none, say so.
- Mock review reports concerns only.

**Apply.** Respect explicit naming decisions by the author and names already used in correspondence
with referees; flag a conflict with meaning or established usage instead of renaming. Preserve
quotations, bibliographic titles, labels and code identifiers. A rename preserves mathematical
meaning: route renames of formal objects to `stat-theory-polish`, and flag uncertain equivalence for
the author. Apply an approved rename to every variant in scope, including visible figure text, then
search for leftovers, and report uses that lie outside the scope or could not be inspected.

## The Symbol Inventory

For a typical methodology paper, the inventory has 30 to 80 symbols. Build it once, audit it before each major revision.

| Symbol | Meaning | First use | Defined here | Last use | Status |
|---|---|---|---|---|---|
| $n$ | Sample size | Abstract, second sentence | Section 2.1 | Throughout | DEFINED LATER |
| $p$ | Dimension | Abstract | Section 2.1 | Throughout | DEFINED LATER |
| $X_i$ | $i$-th observation | Section 2.1 eq. (1) | Section 2.1 | Throughout | DEFINED |
| $\hat\theta_n$ | Proposed estimator | Section 3 eq. (5) | Section 3.1 | Throughout | DEFINED |
| $\mathcal{F}$ | Function class | Section 3.2 | Section 3.2 | Theorems | DEFINED |
| $\sigma$ | Noise standard deviation | Section 4 | NEVER | Simulation | UNDEFINED |
| $\rho$ | Correlation | Application section | Implicit | One use | DEFINED LATER |
| $K$ | Kernel | Section 5 | Section 5.1 | Application | DEFINED |
| ... | ... | ... | ... | ... | ... |

A row with `UNDEFINED` is a defect; fix before submission. A row with `DEFINED LATER` (used before defined) is acceptable for genuinely standard symbols introduced in the abstract; for nonstandard symbols, move the definition earlier.

## The Acronym Inventory

A separate table, shorter, that lists every acronym in the paper.

| Acronym | Expansion | Standard? | First use defines it? | Necessary? |
|---|---|---|---|---|
| MLE | Maximum likelihood estimator | Yes | Yes | Yes |
| MSE | Mean squared error | Yes | No (assumed) | Yes |
| DRAKE | Doubly Robust Adaptive Kernel Estimator | No (homemade) | Yes | No |
| KMR | Kernel Mean Regression | No (homemade) | Yes | Maybe |
| FDR | False discovery rate | Yes | Yes | Yes |
| ... | ... | ... | ... | ... |

A row marked `No (homemade)` and `Necessary? No` should be removed. Replace with a descriptive short name (`the proposed estimator`, `the adaptive kernel estimator`) and let the formal definition do the work.

## Discipline for New Method Names

The Big Four naming convention for a new method is:

- A descriptive phrase used consistently throughout the paper (`the adaptive lasso`, `the doubly robust estimator`)
- A formal mathematical definition with a single symbol (`$\hat\theta_n$`, `$\hat{f}_h$`)
- No acronym

Where the venue and house rules permit a new method acronym, use one only for a central method whose descriptive name is unwieldy. Choose a short, non-contrived acronym and define it with the full name at first use in the introduction. Keep nonstandard acronyms out of the abstract.

`DRAKE` is contrived; the acronym is doing branding work rather than abbreviation work. `ABKE` (`adaptive boosting kernel estimator`) is also contrived. By contrast, `EM` (`expectation-maximization`), `GEE` (`generalized estimating equations`), and `BART` (`Bayesian additive regression trees`) earned their acronyms by becoming standard.

Until the method is well-established, prefer the descriptive phrase. The acronym is a downstream convention.

## Common Notation Failures

### Drift between body and supplement

The body uses $\hat\theta$; the supplement uses $\widehat{\theta}_n$ or $\tilde\theta$. The reviewer cannot tell whether they are the same object. Fix: lock the symbol in a `math_commands.tex` file imported by both files.

### Reuse of a symbol for two objects

The body uses $X$ for the design matrix and $X$ for a random variable in different sections. The reviewer pauses each time. Fix: rename one (typically the random variable becomes $W$ or $Z$).

### Implicit conventions

`Throughout, $C$ denotes a constant that may change from line to line.` is acceptable in a proof but should not be the convention for a result the reader cares about (a rate, an explicit constant in a theorem statement). State the convention once, near the start of the proof, not at the start of the paper.

### Subscripts that drift

$\hat\theta_n$ in the body, $\hat\theta$ in the abstract, $\hat\theta_{n,p}$ in the theorem. Choose one decoration scheme and stick with it; the subscript carries the dependence the reader needs to track ($n$ for sample size, possibly $h$ for tuning parameter), nothing else.

### Function and number conflicts

$f(x)$ used both as a generic function and as a probability density in different sections. Use $f$ for the function and $p$ for the density, or use a different letter, or be explicit in each section.

### Vectors and matrices

Statistics conventions split: ASA journals (JASA) typically bold vectors and matrices ($\mathbf{X}$, $\boldsymbol\theta$); Biometrika does not use distinctive bold for these (rely on italic upper-case $X$ for a matrix, italic lower-case $x$ for a vector). Match the venue. Set the convention in a comment at the top of the LaTeX source.

### Special characters

Avoid hand-rolled bold or italic for emphasis; rely on the math typeface convention. Do not bold scalar symbols in body prose to make a result feel important; the result either is or is not.

## Audit Checklist

For Layers 1 and 2. Run after the manuscript is feature-complete and before the final compile.

- [ ] Every symbol used in the abstract is defined in the abstract or is a standard symbol the venue accepts
- [ ] Every symbol used in the introduction is either standard or defined inline
- [ ] Every symbol used in a theorem statement is defined in the preceding assumption block or definition
- [ ] No symbol is reused for two different objects in the same paper
- [ ] The body and the supplement use the same symbol for the same object (via `math_commands.tex` or equivalent)
- [ ] Generic constants in proofs are isolated to the proof; not promoted into theorem statements
- [ ] Subscript scheme is consistent: same decoration carries the same meaning throughout
- [ ] Vector/matrix typeface follows the venue's convention (bold for ASA, plain for Biometrika; check `stat-venue-checklists.md`)
- [ ] Every acronym is either standard (in the list above) or defined on first use with the full phrase
- [ ] Any new method acronym satisfies the venue and house rules and the conditions under "Discipline for New Method Names"
- [ ] No in-text `w.r.t.`, `s.t.`, `i.f.f.`, `e.g.`, `i.e.` outside parentheses (spell out in body prose)
- [ ] No undefined symbols introduced in figures or tables that are not in the body
- [ ] Notation introduced in the body is not silently redefined in the supplement
- [ ] The abstract uses no acronyms that are not standard

## Common Standard Acronyms

These acronyms can be used without expansion in a Big Four paper.

`AR`, `ARMA`, `AUC`, `ANOVA`, `BART`, `CDF`, `CV`, `EM`, `EE`, `FDR`, `FWER`, `GEE`, `GLM`, `IID` (or `i.i.d.`), `IPW`, `KL`, `KKT`, `LASSO`, `MA`, `MANOVA`, `MAR`, `MCAR`, `MCMC`, `MLE`, `MSE`, `MAE`, `MNAR`, `NMF`, `NPMLE`, `OLS`, `PCA`, `PDF`, `PMF`, `RKHS`, `ROC`, `RV`, `SDE`, `SGD`, `SVD`, `SVM`, `WLOG`.

Field-specific acronyms (`SNP`, `EHR`, `MEG`, `fMRI`, `RCT`) are acceptable in application papers where the domain audience uses them as primary terms.

When in doubt, expand on first use and explain the acronym. The cost of expansion is small; the cost of an undefined acronym reaching the AE is large.

## Integration with the Skill Family

Wired consumers (skills whose SKILL.md points here):

- `stat-polishing`: Layer 3 before the Step 7 plan; Layers 1 and 2 in the final audit pass
- `stat-theory-polish`: Layer 3 for names in statements and proofs; the formal-statement pass's cross-reference drift audit
- `stat-paper-write`: Layer 3 when a name is introduced; the notation and terminology line of Step 8 Final Checks
- `stat-mock-review`: Layer 3 for the central terms (Step 3)

`stat-paper-plan` may also use this reference when listing notation conventions in `PAPER_PLAN.md`. Keep the audit rules here.

When a symbol or acronym audit fails late in the pipeline, the fix is local. The cost of running the audit early is one hour; the cost of skipping it is a referee report point per undefined symbol.
