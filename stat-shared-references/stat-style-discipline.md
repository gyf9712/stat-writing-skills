# Style Discipline for Statistics Papers

Use this reference when writing, polishing, or auditing the prose of a statistics manuscript. The goal is prose that resembles the writing of senior statisticians who publish regularly in the Big Four journals (JASA, Annals of Statistics, JRSS-B, Biometrika), not prose that reads as AI-generated. The measured profile of sixteen recent Big Four papers, the logic of each part, and the standard vocabulary are in `stat-exemplar-calibration.md`.

## When to Read

- Before drafting any section
- During the clarity pass after a first draft
- Before final submission
- When the user says the paper "reads like AI"
- When the user asks for COPSS-style or scholar-style polishing
- After any LLM-assisted writing pass

## Punctuation Discipline

Statistics papers in the Big Four use a relatively narrow set of punctuation. Each mark has a clear job.

**Governing principle: non-essential-avoid, prefer natural language.** The em-dash, prose
parenthesis, rhetorical bold, rhetorical italic, and paragraph-level formatting devices
(run-in `\paragraph{}` headings, structural signposting) are all treated the same way — used
only when genuinely necessary, never as habitual crutches. Colons and semicolons are allowed
sparingly, at the rate published papers use them (see their rules below). The default is plain flowing sentences: if a mark or a formatting
device is doing rhetorical or structural work that ordinary words and sentence boundaries
could do, remove it and rewrite. The per-mark rules below are instances of this one
principle. It applies to prose only; it never touches the **non-negotiable technical
uses** that follow (citation parentheses, equation-number references, math notation,
colons that introduce a display or list, `amsthm`/class-inserted theorem styling) — those
are not stylistic choices and stay.

### The Em-Dash Rule

Do not use em-dashes to connect clauses. The em-dash is the single most reliable AI tell in academic prose. Senior statisticians use em-dashes rarely, mostly for inline definitions or single-word interjections in informal writing. In manuscript prose, prefer commas, periods, or restructuring.

Bad (AI-shaped):
```
The estimator is consistent—even under heavy-tailed errors—and achieves the minimax rate.
```

Good:
```
The estimator is consistent under heavy-tailed errors and achieves the minimax rate.
```

Or:
```
The estimator is consistent. Heavy-tailed errors do not change the conclusion, and it still achieves the minimax rate.
```

If you have to use an em-dash, limit yourself to one per paper, and never use a pair of em-dashes around a parenthetical. Use commas or parentheses for that.

### The Colon Rule

**Colons in body prose are allowed sparingly.** Recent Big Four papers use about 1.3 prose
colons per 1000 words and rarely more than 2.1 (`exemplar_prose_bands.json`). A colon earns
its place when the second part specifies or completes the first: the cases or conditions
that follow, the definition of a term just named, the answer to a question the clause poses.
It is also standard before a display, a list, or a set of labelled conditions, in figure
labels such as `Figure 3: ...`, and in ratios, mathematical notation, and code.

Rewrite as two sentences when:
- The colon stages a reveal, as in `The result is striking: ...`. This is the AI-shaped use.
- A sentence holds more than one colon, or the part after the colon is itself a long sentence
  that would stand alone.
- A period does the same work and the paragraph already has a colon.

Bad:
```
The result is striking: the estimator achieves the parametric rate even in the nonparametric setting.
```

Good:
```
The result is striking. The estimator achieves the parametric rate even in the nonparametric setting.
```

Or:
```
Strikingly, the estimator achieves the parametric rate even in the nonparametric setting.
```

Acceptable:
```
Two regimes arise: the signal is either above the detection threshold or below it.
```

### The Semicolon Rule

**Semicolons in body prose are allowed sparingly.** Recent Big Four papers use about 1.7 per
1000 words and rarely more than 4.3 (`exemplar_prose_bands.json`). The accepted use is to
join two closely related independent clauses, typically a statement and its contrast or its
consequence. Semicolons also separate citation clusters, as in `(Talagrand, 1996; van
Handel, 2014)`, list items that contain commas, and code or mathematical notation.

Rewrite as separate sentences when:
- A sentence holds two or more semicolons outside a list.
- The semicolon is followed by a connective that signals a new step (`; moreover,`, `;
  furthermore,`, `; in addition,`).
- The second clause introduces a new idea rather than completing the first.

Acceptable:
```
The sample mean fails under heavy tails; the median of means does not.
```

Overused semicolon (rewrite):
```
The estimator is consistent; moreover, it is asymptotically normal; furthermore, it achieves the efficiency bound.
```

Rewrite to:
```
The estimator is consistent. It is asymptotically normal and achieves the efficiency bound.
```

### Quotation Marks

Use standard double quotation marks for direct quotation. Avoid scare quotes around technical terms. If a term needs definition, define it inline rather than quoting it. Italics on first use is the preferred convention.

### Parentheses

**Prose parentheses are prohibited.** Restructure the sentence or cut. This house rule is
stricter than published practice, where asides of four or more words occur about once per
1000 words. A parenthetical is almost always evidence that the surrounding sentence tried to carry two ideas.

Permitted uses are limited to:
- Citations `(Author, Year)` and citation clusters
- Equation numbers `(1), (2), (3)` and equation-label references
- Formal cross-references of any kind: section, appendix, theorem, figure, table, and supplement references, as in `(Section~\ref{sec:proof})` or `(Figure 2(a))`
- Assumption, condition, or step labels `(A1), (i), (a)`
- Standard names or acronyms on first use in either order, as in `mean squared error (MSE)` or `MSE (mean squared error)`
- Units, measurement scales, and variable labels, as in `(years)`, `(kg/m^2)`, `(mmHg)`
- Short technical qualifiers, including probability mode, conditioning, uniformity, constant conventions, and representative choices: `(in probability)`, `(almost surely)`, `(conditionally on $X$)`, `(uniformly over $\mathcal{P}$)`, `(up to constants)`, `(say, $c = 1/2$)`
- Short purely mathematical annotations, e.g., `(where $n = |D|$)`, provided the annotation is under about six words and carries a formula

Explanatory prose asides — "for example ...", "i.e., ...", "note that ..." — must be restructured into a full sentence or cut. Sentence-length parenthetical clauses are forbidden even when they contain useful content.

## Emphasis Formatting Discipline

**Manual bold, italics, underlining, small caps, color, boxed text, and display styling are prohibited in body prose.** If a point needs emphasis, rewrite the sentence or promote it structurally to a heading, theorem, remark, table, or figure. Emphasis-as-rhetoric is the strongest single AI tell in academic prose. A draft with three bolded sentences in the abstract and two italicized phrases in the introduction has already lost the senior-statistician voice before any other audit runs.

Permitted uses are limited to two:

1. Italics on the first defined use of a technical term, as in `the *propensity score* is defined as ...`. After the first use, plain text. Nothing else earns italics.
2. Bold for mathematical objects where the target journal's convention requires it, typically vectors and matrices at ASA journals. Never invented locally. Biometrika does not use bold vectors at all.

Everything else, including all rhetorical bold and italic, is prohibited. In particular, do not bold or italicize:
- Assumption labels, condition labels, theorem/lemma/corollary claim sentences
- Contribution list items, "key findings," "main result," or "our contribution" markers
- Figure captions and table titles — the class handles typography
- Sentences carrying rhetorical weight, e.g., "this is *crucial*", "we *strongly* emphasize"
- Any content in the abstract, introduction, or discussion, under any pretext

Theorem, lemma, proposition, corollary, definition, assumption, and remark headers typeset by `amsthm` or the journal's class do not count as manual emphasis. The class inserts them. Table column headers produced by the table code do not count either.

### What counts as journal-conventional

- Theorem, lemma, proposition, corollary, definition, assumption, and remark headers as styled by `amsthm` or the journal's class. These are typeset by the class. The author does not insert manual bold.
- Mathematical objects rendered in their canonical typeface: boldface for vectors and matrices when the venue uses that convention, calligraphic for sets, blackboard for number systems. Do not invent a new bold convention.
- Italics on the first defined use of a technical term, as in `the *propensity score* is defined as ...`. After the first use, plain text.
- Table column headers and panel labels when produced by the table or figure code, not by manual emphasis in the prose.

### What is banned regardless of venue

- Bolded sentences or phrases in the body, abstract, introduction, theorem statements, or discussion to convey importance.
- Italicized rhetorical phrases such as "this is *crucial*" or "we *strongly* emphasize".
- Manual bolding of contribution items, claim sentences, or "main result" labels.
- Color in body prose. Color belongs in figures, used for data, not for words.
- Underlining anywhere in the manuscript.
- Bolded text inside figure captions or table titles unless the journal class does it for you.
- Run-in `\paragraph{}` / `\subparagraph{}` headings used as prose-emphasis or rhetorical labels inside a section. They are acceptable where the journal class or supplement convention uses them as genuine low-level headings, proof-object headers, or semantic stage labels in a long proof; in those cases the heading must name the mathematical object or stage, not sell the result. Otherwise use a real subsection when a break is structurally warranted, or let a natural prose transition carry it. Do not fragment exposition into many short paragraphs as a substitute for connective writing either — non-essential-avoid applies to paragraph-level formatting as much as to inline marks.

### Venue-specific notes

| Venue | Emphasis policy |
|---|---|
| Biometrika | Strictest. Verbal phrases in italic or bold are not used. Even vectors and matrices are not set in distinctive bold type by house convention. Use the class's defaults. Captions carry symbol descriptions in plain text. |
| Annals of Statistics | Avoid excessive italics and bold face. Theorem and remark headers are produced by the `imsart` class. Do not add manual bold. |
| JASA and other ASA journals | Italics for emphasis are used sparingly. Vectors and matrices are typeset in bold by ASA convention. |
| JRSS-B, JRSS-A, JRSS-C | Local macros and special formatting are discouraged. Theorem, caption, and heading formatting is left to the journal class. |
| AOAS, Bernoulli, EJS | Follow `imsart` defaults. Do not override with manual emphasis. |
| Biostatistics, JCGS | Class-driven formatting. Rhetorical emphasis is not part of the house voice. |

When in doubt, fall back to the strictest rule: no manual emphasis. The senior-statistician voice carries its own weight. It does not need typography to assert importance.

## AI-Template Patterns to Avoid

The following patterns appear with high frequency in LLM-generated academic prose. Remove them.

### Formulaic Section Openings

Do not start sections with templated meta-commentary.

Avoid:
- "In this section, we ..."
- "This section is organized as follows."
- "Here, we present ..."
- "We now turn to ..."
- "In what follows, ..."

Replace with the content itself. The reader knows they are at the start of a section. A
one-clause preview that names the content is acceptable and common in published papers, as in
`This section shows that the bootstrap is consistent when $p/n \to 0$`. What is avoided is
the opener that announces without saying anything.

### Empty Connectives

Avoid AI's favorite filler phrases:
- "It is worth noting that"
- "Importantly,"
- "Notably,"
- "Crucially,"
- "Interestingly,"
- "Significantly,"
- "Of particular note"
- "It should be noted that"
- "We emphasize that"

These phrases waste space and do not change the reader's behavior. If something is worth noting, write it. If something is important, the importance should be evident from the content.

### Padding Verbs and Nouns

Watch for these patterns:
- "perform an analysis of" → "analyze"
- "make use of" → "use"
- "in order to" → "to"
- "due to the fact that" → "because"
- "a number of" → "several" or a specific number
- "the majority of" → "most"
- "at this point in time" → "now"
- "the question of whether" → "whether"

### Vague Quantifiers

Replace with specific values when known:
- "extensive simulations" → "1000 Monte Carlo replications across 12 scenarios"
- "a wide range of settings" → "$n \in \{200, 500, 2000, 5000\}$ and $p \in \{20, 100, 500\}$"
- "many existing methods" → "the four methods in Table 2"
- "various applications" → name the applications

### Hedge Stacking

Avoid stacking multiple hedges:
- "may potentially suggest" → "suggests"
- "could possibly indicate" → "indicates"
- "might be able to" → "can"
- "appears to potentially" → "appears to"

Use a single hedge when uncertainty is genuine.

### Generic Conclusions

Avoid generic closing sentences:
- "This work opens exciting new avenues for future research."
- "We hope this work will inspire future investigations."
- "Our contributions push the frontier of ..."
- "This methodology has wide-ranging implications."

Replace with specific statements about what the work enables.

### AI Watchwords (Watchlist, Not Blacklist)

The following words appear with disproportionate frequency in LLM prose. Treat the list as a watchlist, not an automatic ban list. Many of these words have legitimate technical uses. Flag rhetorical uses and keep technically necessary ones.

- delve, delving, delve into
- pivotal, crucial, paramount, vital
- landscape, tapestry, realm
- underscore, underline, illuminate, elucidate
- unveil, unearth, uncover (when no veil or earth was present)
- noteworthy, remarkable, striking, intriguing
- intriguingly, fascinatingly, notably (as a decoration)
- foster, galvanize, harmonize, hone
- paradigm, paradigm shift, transformative
- robust (when no robustness is being tested)
- novel (when no novelty is being established)
- comprehensive (when no comprehensiveness is being demonstrated)
- nuanced, holistic (often vague)
- leveraging, leverage (when "use" works)
- in this paper, our work, our contribution (when redundant with section context)

For each candidate occurrence, ask three questions:

1. Does the word carry information that a reader could not infer from the surrounding sentence?
2. If the word were cut, would the sentence become weaker, or would it just shorten?
3. Is the word doing real technical work, as in `leveraging the asymptotic equivalence in Lemma 3`, or is it rhetorical decoration?

Keep when (1) or (3). Cut otherwise.

### Biometrika-Style House Bans

Biometrika and similar concise-prose venues enforce additional hard bans that are useful Big-Four-wide:

- "Note that" at the start of a sentence. Either the next clause is worth saying, in which case start with the content, or it is not, in which case cut. Replace `Note that the estimator is consistent.` with `The estimator is consistent.`
- "Is given by" in mathematical phrasing. Prefer the direct relation. `The estimator $\hat\theta$ is given by $\hat\theta = (X^\top X)^{-1} X^\top y$.` becomes `The estimator is $\hat\theta = (X^\top X)^{-1} X^\top y$.` or `Define $\hat\theta = (X^\top X)^{-1} X^\top y$.`
- Homemade method acronyms. Big Four journals, and Biometrika most aggressively, discourage acronyms for new methods. A method named `Doubly Robust Adaptive Kernel Estimator (DRAKE)` reads as ML-style branding, not statistics. Prefer a descriptive short name such as `the adaptive kernel estimator` or `the proposed estimator`, and let the formal definition do the work. Acronyms for standard objects such as MLE, MCMC, GLM, MSE, KL, and OLS are fine.
- Unnecessary abbreviations. Avoid in-text abbreviations like `w.r.t.`, `s.t.`, or `i.f.f.` in body prose. Spell them out as `with respect to`, `subject to`, or `if and only if`. Mathematical shorthand inside displayed equations is fine.
- "It can be shown that" without saying where it is shown. Either prove it now, cite a result by number, or remove the claim.
- "In this paper" / "In this work" repeated across sections. The reader knows where they are. Cut on sight in body sections. Use sparingly in the abstract and introduction if at all.

### Hyphenated Noun-Adjective Discipline

Reduce the habit of turning a noun into an attributive adjective by hyphenation. The productive offenders are the `-based`, `-driven`, `-type`, `-induced`, `-dependent`, `-wise`, `-specific` family, and stacked noun premodifiers. Default to a prepositional phrase or the plain noun. Use the hyphenated form only when it is an established term of art or the prepositional rewrite is genuinely clumsier.

The reason is concision and parse cost. A noun-rooted hyphenated adjective compresses a relation into a premodifier, which raises the reader's parse load, and stacks of them read as jargon density. Senior statisticians unpack the relation into a preposition or a verb, which the reader processes in order. This is the word-level analog of the figure rule "move information out of the title and into the caption". Move the relation out of the premodifier and into the sentence.

Reduce (rewrite by default):

| Premodifier | Prefer |
|---|---|
| "a kernel-based estimator" | "an estimator based on kernels", or "a kernel estimator" (standard, no hyphen needed) |
| "a likelihood-based test" | "a test based on the likelihood" |
| "a model-driven procedure" | "a procedure driven by the model" |
| "a tuning-parameter-dependent rate" | "a rate that depends on the tuning parameter" |
| "a simulation-based comparison" | "a comparison using simulation" |
| "a sparsity-induced bias" | "the bias induced by sparsity" |
| "a coordinate-wise update" | "an update over each coordinate" (or keep if standard in the optimization subfield) |
| stacked: "a high-dimensional sparse-regression-based variable-selection procedure" | "a procedure for variable selection in high-dimensional sparse regression" |

Keep the following established terms without rewriting: high-dimensional, finite-sample, large-sample, low-rank, closed-form, real-valued, second-order, worst-case, well-specified, sub-Gaussian, data-driven and model-based where they are the recognized term of art in the subfield. These are read as single lexical units, not as compressed relations.

Before keeping a hyphenated noun-adjective, ask whether it is a standard term the reader expects as one unit, or an ad-hoc nominal compression the author formed to save a few words. Keep the former. Unpack the latter, and unpack on sight when two or more stack before a single noun.

### No Coined Terminology; De-Jargonize

Do not invent new terms, names, or nomenclature for a concept, quantity, phenomenon, condition, or principle when the field already has a standard term or when a plain descriptive phrase would do. Use the established word. Coined vocabulary makes a reader stop, hunt for a definition, and suspect the novelty is in the label rather than the mathematics. Invented terminology reads as branding, and dressing a simple idea in technical-sounding vocabulary to make it appear deeper is a form of overclaiming, not depth (apparent depth is appearance, not substance).

This generalizes the homemade-method-acronym rule beyond acronyms to *all* coinage. It applies to invented concept nouns and named "effects", "gaps", "principles", or "phenomena" just as much as to method acronyms.

| Coined (avoid) | Prefer |
|---|---|
| "we call this the *informativeness gap*" (for a plain difference of risks) | "the difference in risk between the two estimators" |
| "the *harmonization effect*" | describe the mechanism: "the variance reduction from pooling the two samples" |
| "our *alignment principle*" | state the condition: "the requirement that the score functions share a common direction" |
| "the *proposed estimator*, which we term MERGE" | "the proposed estimator" (name it descriptively, or not at all until it recurs) |

De-jargonize as the default: when a sentence carries an invented technical noun, ask whether a standard term or a description of the actual mechanism says the same thing more plainly. If so, use that. The reader should meet new vocabulary only when a genuinely new object recurs often enough to need a short handle, and then it is named descriptively and defined at first use, not coined for effect. The mechanics of the sole legitimate exception — naming a genuinely new method or estimator — live in the "Discipline for New Method Names" section of `stat-notation-audit.md`; prefer a descriptive phrase, and let the formal definition, not the label, carry the novelty.

### The Rule-of-Three Tic

LLMs habitually produce three-item lists such as "X, Y, and Z." This becomes a tic when used reflexively. Vary list lengths. Single items, pairs, and quadruples are also valid. Cut items that are duplicative.

Avoid:
```
The method is fast, accurate, and scalable.
```

When all you have evidence for is speed and accuracy, write:
```
The method is fast and accurate.
```

### Excessive Topic Sentences

LLMs often begin every paragraph with a topic sentence that summarizes the paragraph. This is appropriate for some paragraphs but becomes formulaic when applied universally. Vary openings. Some paragraphs should begin with evidence or observation and build to the conclusion.

## Defensive Prose

State what holds and what it covers. A manuscript is not a reply to objections nobody has raised. Read every sentence that negates, concedes or limits, and put it in one of two classes.

### Substantive: keep

The sentence carries something the reader needs in order to use or judge the result:

- hypotheses, quantifiers, and the scope of a guarantee
- a distinction between concepts, such as identification and power, or association and intervention
- a negative mathematical result: impossibility, a lower bound, a counterexample, a property that fails
- a specific open question, with the step that blocks it
- evidence that does not favor the method: a relevant comparison it does not win, a setting where performance declines, the range actually studied
- a disclosure needed to judge the evidence: post hoc choices, exclusions, departures from a registered plan, anything the venue requires

Deleting any of these is selective reporting, not concision.

### Defensive: delete, or restate as what holds

| Pattern | Defensive | Rewrite |
|---|---|---|
| Disclaiming a claim nobody made | "We do not claim that the estimator is optimal in every regime." | Delete. The theorem names its regime. |
| Negation before the point | "The procedure does not merely test the null. It also localizes the change." | "The procedure tests the null and localizes the change." |
| Excusing a comparator or a design | "This tuning is, if anything, generous to the competing method." | State how the competing method is tuned, and stop. |
| Two readings, neither examined | "The gap may reflect the bias term, or it may reflect simulation noise." | Report the gap with the reading a check supports, or with no reading. |
| A condition explained again and again | The text after the theorem, a caption and the discussion each warn that (A3) is needed. | The claim carries "under (A3)" as a clause wherever it is made. The explanation appears once. |
| Disclaiming caption | "These curves are specific to this design and are shown for illustration." | Name the design and what is plotted. |
| Draft history and process narration | "An earlier version of this proof was incomplete." "We then reran the study." | State the argument and the design in the present tense. Changes belong in the response letter. |

### Qualifiers requested in review

When a referee simulation, a Codex pass or a claim audit asks for a limitation, repair the claim itself: narrow it, or attach the condition to it, stated once and positively. Do not leave the broad claim standing and append a disclaimer. After each review round, sort the added qualifiers by the two classes again.

### Check the edit

Compare every rewritten or deleted sentence with the original for object, quantifier, condition, strength and evidence range. A deletion takes no fact or condition with it. When the class is unclear, keep the sentence and ask the author.

`latex_audit.py` lists some fixed wordings as `defensive_*` candidates with file and line. Most defensive sentences have no fixed wording, so the list does not replace reading.

## Paragraph Discipline

### Length

In recent Big Four papers the median paragraph has 3 to 4 sentences (per-paper medians mostly 2.5 to 4)
and the 90th percentile is about 7. Aim for 2 to 5 sentences and rarely exceed 7. A
one-sentence paragraph is acceptable as the lead-in to a display, a theorem, an algorithm, or a list.
Elsewhere, a run of one-sentence paragraphs fragments the argument.

Avoid:
```
The estimator is consistent.

It is also asymptotically normal.

Furthermore, it achieves the efficiency bound.
```

Use:
```
The estimator is consistent. Under Assumption (A2), it is asymptotically normal at rate $\sqrt{n}$, and the limiting variance achieves the semiparametric efficiency bound of Bickel et al. (1993). The variance is estimable from the data, allowing standard inference.
```

### Internal Structure

Each paragraph should:
- Develop one main idea
- Move from old information to new information
- End on the point that matters most
- Connect to the surrounding paragraphs through content, as in "Linking Sentences and Paragraphs" below

A paragraph that needs `Moreover`, `Furthermore`, and `In addition` to connect its sentences usually contains material that should be split or cut.

### Topic Sentence Variation

Not every paragraph needs a topic sentence. Some natural variations:

- Topic sentence first, support after: classical pattern
- Setup first, conclusion last: useful for argument paragraphs
- Question first, answer body: useful for transitions
- Observation first, explanation after: useful for results sections

### Linking Sentences and Paragraphs

These rates describe main-text exposition. Links between displays inside a proof follow
`stat-theory-writing.md`.

Published papers carry much of their logic through content and use few connectives, each naming a
relation that holds. Measured on the sixteen papers in `stat-exemplar-calibration.md`:

- Inside a paragraph, a median 18% of sentences open with a logical connective (10th to 90th
  percentile across papers, 13% to 22%). The others carry no detected connective. They open on their
  subject, on a condition (`Under Assumption 2`, `When $p > n$`), or on a back-reference.
- The next sentence often starts from a term of the one before. In a median 28% of adjacent pairs
  it repeats, within its first eight words, a content word of the previous sentence, against 10% for
  random pairs from the same paper.
- Among the sentence openers counted, `This` is the most frequent, about 1.7 per 1000 words against
  0.7 for `However`. It refers back to the previous statement. Add the noun (`This bound`, `These
  estimators`) when the referent could be ambiguous.
- Paragraphs open on their subject, on a condition, or with a sequence marker (`We now`, `Finally`).
  A median 2% open with a contrast, consequence or additive connective, and nine in ten
  sentence-initial `However` sit inside a paragraph.

How to link:

1. Old before new. Open a sentence on what the reader already has (the object, quantity or result
   just introduced) and end on what is new. When two sentences do not connect, reorder them or
   repeat the key term before reaching for a connective.
2. Use a connective only when the relation it names holds, and choose the word that names it:
   - contrast: `However`, `In contrast` (sentence-initial `But` and `Yet` are rare);
   - consequence: `Thus`, `Therefore`, `Hence` (sentence-initial `So` and `Consequently` are rare);
   - specification, from a general claim to a case: `In particular`, `For example`, `Specifically`;
   - sequence through an argument or a section: `We now`, `Then`, `Finally`, `First, ... Second, ...`;
   - comparison: `Similarly`;
   - addition: `In addition`, `Moreover`, sparingly (item 3);
   - summary: `In summary`, rare in the main text.
3. Additive connectives (`Moreover`, `Furthermore`, `In addition`, `Additionally`, `Also`) are less
   frequent than contrast, consequence, specification or sequence connectives: a median 0.8 per
   1000 words in total, 10th to 90th percentile 0.4 to 1.25. A paragraph that strings several
   together is a list of points. Give the points an order or a common claim, or split the
   paragraph.
4. Contrast and consequence usually sit inside the paragraph, next to what they contrast with or
   follow from. A paragraph may open with one when the whole paragraph contrasts with, or follows
   from, the previous one. Otherwise the link between paragraphs goes in the content of the new
   paragraph's first sentence: it names the object the previous paragraph ended on, or the question
   it left open. Section-level transitions follow "Section openings and transitions" in
   `stat-exemplar-calibration.md`.
5. Do not patch a gap between two sentences with an empty connective (`Importantly`, `Notably`) or
   a stack of connectives. If no relation can be named, the sentences may not belong together.
6. A paragraph of unconnected statements reads as a list. Each sentence should connect to the one
   before through a shared term, a back-reference, a condition or a connective.

`prose_metrics.py` reports `connective_share_inner`, `connective_share_par_open` and
`additive_per_1000` against these ranges. A value outside the range is a reason to read the
passage, never a target. Do not add or remove connectives to move the number; a low share in
well-linked prose is fine.

Avoid:
```
The estimator converges at the minimax rate under Assumption 1. Moreover, under Assumption 1, $\sqrt{n}(\hat\theta-\theta)$ converges in distribution to $N(0,\sigma^2)$ with $\sigma^2 > 0$, and $\hat\sigma^2$ is consistent for $\sigma^2$. Furthermore, the Wald intervals $\hat\theta \pm z_{1-\alpha/2}\hat\sigma/\sqrt{n}$ have asymptotically correct coverage. Additionally, the constant in the rate grows with the dimension.
```

Use:
```
Under Assumption 1 the estimator converges at the minimax rate, but the constant in the rate grows with the dimension. Under the same assumption, $\sqrt{n}(\hat\theta-\theta)$ converges in distribution to $N(0,\sigma^2)$ with $\sigma^2 > 0$, and $\hat\sigma^2$ is consistent for $\sigma^2$. By Slutsky's lemma, the Wald intervals $\hat\theta \pm z_{1-\alpha/2}\hat\sigma/\sqrt{n}$ therefore have asymptotically correct coverage.
```

Both versions make the same claims under the same assumption and normalization. The second puts
the qualification next to the rate it qualifies, opens each later sentence on what the previous one
introduced, and names the tool that turns the centred limit and the consistent variance into coverage. A connective that states an
inference (`so`, `therefore`, `hence`) is itself a mathematical claim: write it only after checking that
the inference holds under the stated conditions, and otherwise keep the assertions side by side.

## Bullet Point Discipline

Statistics papers use bullet points sparingly. Look at any recent JASA or AoS paper. Bullet points are rare outside contribution lists and assumption lists.

When bullets are appropriate:
- Listing 2 to 4 parallel contributions in the introduction, though most published papers state them in prose
- Listing assumptions
- Listing items in a simulation study setup
- Listing components of an algorithm

When bullets are inappropriate:
- Inside continuous prose where prose would work
- For two-item lists (use a sentence)
- In the discussion to enumerate implications
- As substitutes for argument

Prefer prose by default. The natural unit of statistical writing is the paragraph, not the bullet.

### Contribution Lists

Most recent Big Four papers state contributions in prose, with parallel openers such as First and Second; 6 of 16 introductions contain any list. When using a list:
- Use a numbered list rather than bullets when there is a meaningful order
- Each contribution should be 1 to 3 lines
- Be specific and falsifiable
- 2 to 4 items, rarely more

```latex
\begin{enumerate}
\item We establish the minimax rate of convergence for estimating $f \in \mathcal{W}^{s,2}(L)$ in the heavy-tailed setting (Theorem~\ref{thm:upper}--\ref{thm:lower}).
\item We propose an estimator that achieves this rate adaptively, without knowledge of the smoothness $s$ (Section~\ref{sec:method}).
\item We verify the theoretical predictions in simulations and apply the method to [dataset], where we find [substantive result] (Section~\ref{sec:application}).
\end{enumerate}
```

## COPSS-Style Scholar Writing Patterns

COPSS Presidents' Award winners and similar senior statisticians write with characteristic patterns. Modeling these helps reduce AI-shaped prose.

### Confidence Without Hype

Senior statisticians make confident claims supported by precise evidence. They do not pile on adjectives.

Avoid:
```
Our remarkable and groundbreaking new estimator achieves unprecedented performance.
```

COPSS-style:
```
Our estimator achieves the minimax rate under weaker conditions than previously available.
```

### Plain Verbs

Prefer plain, active verbs:
- "we propose" rather than "we put forward"
- "we prove" rather than "we provide a rigorous demonstration that"
- "we show" rather than "we present results indicating"
- "the estimator achieves" rather than "the estimator is shown to attain"

### Active Voice, with Restraint

Use active voice for the paper's actions: "We propose," "We prove," "We show." Use passive voice when the agent does not matter: "The data were collected in 2018."

Avoid the AI passive: "It can be shown that ..." This is almost always weaker than naming the agent: "We show that ..." or just stating the result.

### Connective Restraint

Published papers use few connectives, and each one names a relation. The measured rates and the rules are in "Linking Sentences and Paragraphs". `However` for a genuine contrast is standard: all sixteen exemplar papers use it, about 0.7 per 1000 words. Avoid two in nearby sentences. Prefer `Thus` or `Therefore` to `Consequently`, and `and` inside a sentence to `Moreover` or `Furthermore` between sentences. Inside a sentence, `but` and `so` are fine.

### Mathematical Precision Over Adjectival Praise

Compare:

AI-shaped:
```
This is a powerful and elegant result, with far-reaching implications for the field.
```

COPSS-style:
```
This result extends the rate of Bickel and Levina (2008) from $p = O(n)$ to $p = O(n^2)$ under the same moment conditions.
```

The second sentence is specific, falsifiable, and tells the reader what to compare. The first sentence tells the reader to be impressed.

### Modesty With Precision

Senior statisticians are precise about what they have done and modest about what they have not. They tell the reader the boundaries clearly.

Example:
```
Theorem 1 establishes consistency under sub-Gaussian errors. We do not know whether the result extends to sub-exponential errors; the argument in Lemma 3 uses sub-Gaussianity at a critical step. We leave this as an open question.
```

This is stronger writing than either overclaiming or hedging without specifics.

### Sentence Rhythm

Vary sentence length. A paragraph of all short sentences feels choppy. A paragraph of all long sentences feels dense. Senior statisticians mix short, declarative sentences such as "This is the main result." with longer sentences that develop nuance.

A pattern that often works:
- Open with a medium-length sentence stating the point
- Follow with one or two longer sentences that develop it
- Close with a shorter sentence that lands the conclusion

### Reference Restraint in Math

When stating mathematical results, do not over-cite. Cite the predecessor whose result you are improving and the paper whose technique you are using. Do not cite five papers for a single concept.

Acceptable:
```
The argument follows the chaining technique of Talagrand (1996), adapted to handle the dependence in our setting.
```

Less acceptable:
```
The argument follows the chaining technique (Talagrand, 1996; van Handel, 2014; Vershynin, 2018; Wainwright, 2019), adapted to handle the dependence in our setting.
```

The reader can find the secondary references through Talagrand's paper.

## Section-Specific Style Notes

### Abstract

Senior statisticians' abstracts:
- Make a specific claim in the first sentence
- Include one quantitative result
- Avoid the words "novel," "groundbreaking," "comprehensive"
- Are short: recent Big Four abstracts run about 140 to 210 words (median 176), Biometrika about 110 to 140
- End with the boundary or implication, not a generic platitude

### Introduction

Senior statisticians' introductions:
- Cite the problem's origin clearly (a foundational paper from decades ago is fine)
- Frame the gap as a specific technical question, not as a vague field-wide need. Make it concrete with one named method that fails in one regime
- State the contribution in plain language before stating it mathematically
- Avoid the AI introduction pattern of "Recent advances in X have led to Y"
- State contributions in prose or as 2 to 4 numbered items, each with its condition

### Method and Theory Sections

- State definitions before they are used, not interleaved with derivations
- State assumptions before stating theorems that use them
- After each main result, give a short reading (published median three sentences): the plain meaning, the conditions in familiar cases, a comparison with the best known rate or the naive estimator, and a one-clause proof pointer. Do not place two results back to back without it; a pair of closely related results can share one reading
- Do not bullet-point the implications of a theorem. Develop them in prose

### Simulation Sections

- Start with a substantive purpose sentence (the theorem or question the study checks), then the design; no meta-commentary
- Report results as observations, then interpret: trend, mechanism, link to the theorem
- Keep performance numbers in tables and figures; the prose quotes few or none
- Use tables for primary numerical results, figures for patterns and convergence
- Honest about when the proposed method underperforms

### Discussion

- Statisticians' discussions are measured. No hype, no future-work platitudes
- Specific open problems with technical content
- Limitations stated plainly where their cost arises, or as specific open problems, not buried in hedges. None of the sixteen papers in `stat-exemplar-calibration.md` has a standalone limitations section
- No bullet-pointed implications

## How to Audit Your Own Prose

Run this checklist on any section:

- [ ] Read the section aloud. Where do you stumble?
- [ ] Count em-dashes. Cut all but at most one across the paper.
- [ ] Count body-prose colons. Keep those that introduce a display, list, or specification; split reveal colons and any second colon in a sentence. Aim at or below about 2.1 prose colons per 1000 words.
- [ ] Count body-prose semicolons. Keep one that joins two closely related clauses; split chains and `; moreover,`-type joins. Aim at or below about 4.3 per 1000 words.
- [ ] Count body-prose parentheticals. Zero permitted except for citations, equation numbers, formal cross-references, assumption/step labels, acronym first use, units, short technical qualifiers such as `(in probability)`, and short mathematical annotations under about six words (the full list is under Parentheses above). Restructure or cut every other parenthetical.
- [ ] Count manual `\textbf{...}`, `\emph{...}`, and `\underline{...}` in body prose. Zero permitted except italics on first defined use of a technical term and venue-mandated bold for vectors and matrices. Everything else is cut, including bold on contribution items, "key findings," theorem-claim sentences, and abstract phrases.
- [ ] Count italic phrases used for emphasis rather than for term definition. Cut every one.
- [ ] Read every sentence-initial connective. Keep it when the relation it names (contrast, consequence, specification, sequence, comparison, addition, summary) holds; otherwise cut or replace it. Move a contrast or consequence off a paragraph opening unless it relates the whole paragraph to the previous one, and break up runs of additive connectives. Where two sentences do not connect, reorder them or repeat the key term before adding a connective (see "Linking Sentences and Paragraphs").
- [ ] Look for "It is worth noting that," "Importantly,", "Notably,". Cut them all.
- [ ] Look for "Note that" at sentence start. Cut and rewrite.
- [ ] Look for "is given by". Replace with a direct relation or `Define ...`.
- [ ] Look for "delve," "pivotal," "landscape," "underscore," "unveil." Replace or cut.
- [ ] Look for rule-of-three lists. Are all three items pulling weight?
- [ ] Look for empty section openings. Replace with content.
- [ ] Run `python stat-shared-references/scripts/prose_metrics.py --main <paper.tex> --bands stat-shared-references/exemplar_prose_bands.json` and review each CANDIDATE against `stat-exemplar-calibration.md`.
- [ ] Look for homemade method acronyms. Replace with a descriptive short name.
- [ ] Look for coined terminology of any kind: invented concept nouns, named "effects", "gaps", "principles", or "phenomena". Replace with the field's standard term or a plain description of the mechanism. De-jargonize; do not use invented vocabulary to make a simple idea look deeper.
- [ ] Look for in-text `w.r.t.`, `s.t.`, `i.f.f.`. Spell out in body prose.
- [ ] Look for `-based`, `-driven`, `-type`, `-induced`, `-dependent`, `-wise` premodifiers and stacked noun-adjectives. Unpack to a preposition or verb unless the term is standard. Unpack on sight when two or more stack before one noun.
- [ ] Read every sentence that negates, concedes or limits against "Defensive Prose". Keep the substantive ones. Delete or restate the rest.
- [ ] Check that every paragraph develops one idea.
- [ ] Check that bullets only appear in contribution lists, assumption lists, algorithm descriptions, and other places where bullets are genuinely appropriate.
- [ ] Check that each sentence either states a fact, makes an argument, or transitions. Cut sentences that do none of these.

## What Replaces AI Tics

When you cut AI tics, you have to put something in their place. Usually that something is content. If cutting "Importantly, X" leaves "X" and the reader does not appreciate that X is important, the answer is not to add back "Importantly,". The answer is to provide the evidence or context that makes X's importance visible.

This is why audit and revision often shorten a paper. AI-shaped prose hides thin content behind connective machinery. Once the connectives come out, the thinness becomes visible, and the writer either supplies the missing content or cuts the section.

## Final Note: Voice

The voice that comes out of these rules is a confident, plain, mathematical voice. It reads like a researcher who knows the result well and is telling you what they found and why it matters. It does not read like an enthusiastic but vague summary written by someone who has not done the work.

When the voice is right, the reader trusts the paper. When the voice is wrong, the reader doubts even sound results.
