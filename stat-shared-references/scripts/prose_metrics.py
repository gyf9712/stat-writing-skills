"""
prose_metrics.py — measured prose profile of a statistics manuscript, and where a draft
sits against the published Big Four exemplars.

The same measurement builds the exemplar bands and checks a draft, so a number quoted in
the writing guidance can be re-derived from the papers.

Usage
-----
    # profile one manuscript
    python prose_metrics.py --main paper.tex [--json-out profile.json]

    # compare a draft with the exemplar bands shipped next to this script
    python prose_metrics.py --main draft.tex --bands exemplar_prose_bands.json

    # rebuild the bands from exemplar profiles (one JSON per paper, from the first form)
    python prose_metrics.py --build-bands A.json B.json ... --out exemplar_prose_bands.json

What is measured (main text only; appendix, supplement, bibliography and
acknowledgements excluded; theorem-like statements, proofs, captions, algorithms and
displays are not prose):
  abstract and introduction length, sentences per paragraph, words per sentence,
  commentary sentences after a main result, punctuation and emphasis per 1000 words,
  "we" per 1000 words, hedges per 1000 words, sentence-initial logical connectives
  (inside paragraphs, at paragraph openings, additive ones per 1000 words), lists,
  footnotes, section and result counts, a closing roadmap sentence.

Findings
--------
  INFO       the metric and the exemplar band.
  CANDIDATE  the draft lies outside the exemplars' 10th-90th percentile range; a
             signal to look at, never a rule. Exit code is 0 unless invocation fails (2).
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from latex_audit import read_tex_source  # noqa: E402  (strips comments, inlines \input)

SCRIPT_VERSION = "1.5.0"

THEOREM_DEFAULTS = {"theorem", "lemma", "proposition", "corollary", "definition", "assumption",
                    "condition", "remark", "example", "conjecture", "claim", "fact", "property",
                    "hypothesis", "thm", "lem", "prop", "cor", "defn", "def", "assump", "rem", "ex"}
MAIN_RESULT_KINDS = {"theorem", "proposition", "corollary"}
DISPLAY_ENVS = r"(?:equation|align|alignat|gather|multline|eqnarray|flalign|displaymath)\*?"
FLOAT_ENVS = r"(?:figure|table|algorithm|algorithm2e|algorithmic|wrapfigure|sidewaystable|tikzpicture)\*?"
END_OF_MAIN = [r"\\appendix\b", r"\\begin\{appendix\}", r"\\begin\{appendices\}", r"\\bibliography\{",
               r"\\begin\{thebibliography\}", r"\\printbibliography", r"\\section\*?\{\s*Appendi",
               r"\\section\*?\{\s*Supplement", r"\\section\*?\{\s*Acknowledg", r"\\begin\{acks?\}"]
# A main-text section of proofs is excluded from the prose measures, but the text after it still counts.
PROOF_SECTION_RE = re.compile(r"(?:Technical\s+)?Proofs?(?:\s+of\s+(?:the\s+)?(?:main\s+)?(?:results?|theorems?|"
                              r"lemmas?|propositions?|corollar\w*)\b.*|\s+of\s+(?:Theorem|Lemma|Proposition|"
                              r"Corollary)\b.*)?\s*$", re.I)
LIST_ENVS = r"(?:itemize|enumerate|description)"
LIST_BEGIN = r"\\begin\s*\{" + LIST_ENVS + r"\}"
# Promotional adjectives and intensifiers; "significant" is left out (it is a statistical term).
HYPE_RE = re.compile(r"\b(?:novel|state[- ]of[- ]the[- ]art|groundbreaking|remarkabl[ey]|crucial(?:ly)?|"
                     r"powerful|superior|outperforms?|outperforming|unprecedented|cutting[- ]edge|"
                     r"seamless(?:ly)?|game[- ]chang\w*|revolutionar\w*|elegant(?:ly)?)\b", re.I)
INTENSIFIER_RE = re.compile(r"\b(?:very|extremely|highly|greatly|dramatically|tremendously|vastly|"
                            r"truly|clearly|obviously|essentially)\b", re.I)
# Filler openers that the style guide lists as AI tells.
FILLER_RE = re.compile(r"\b(?:It is worth (?:noting|mentioning|pointing out)|It should be noted|Importantly|Notably|"
                       r"Interestingly|Crucially|Remarkably|Of particular note|We emphasi[sz]e that)\b")
THIS_SECTION_RE = re.compile(r"^In this (?:section|subsection)\b")
HEDGE_RE = re.compile(r"\b(?:may|might|could|possibly|perhaps|somewhat|relatively|arguably|likely|"
                      r"seems?|appears? to|tends? to|potentially)\b", re.I)
# Sentence-initial connectives, by the relation they name. Fillers ("Importantly") and "Note that"
# are counted separately; condition openers ("Under", "When") and back-references ("This") are links
# carried by content, not connectives.
CONNECTIVES = {
    "contrast": r"However|In contrast|By contrast|On the other hand|Nevertheless|Nonetheless|Instead|"
                r"Conversely|Yet|But|Still,|Rather,",
    "consequence": r"Thus|Hence|Therefore|Consequently|So,|So (?:we|the|it|this|these|X)|As a result|As a consequence|Accordingly",
    "addition": r"Moreover|Furthermore|In addition|Additionally|Also|Besides|Further,",
    "comparison": r"Similarly|Likewise|Analogously",
    "specification": r"For example|For instance|In particular|Specifically|Namely|That is,|In other words|"
                     r"Equivalently|More precisely|More specifically|More generally|Indeed|In fact",
    "sequence": r"(?:First|Second|Third|Fourth)(?:ly)?(?:,| we| suppose| consider| assume| note| let| recall)|"
                r"Finally|Lastly|Next|Then|Now|"
                r"We (?:now|next|first|then|finally)|To this end|To that end|To do so",
    "summary": r"In summary|Overall,|In short|To summari[sz]e|Taken together|In conclusion|In sum",
}


def _connective_rx(kinds) -> re.Pattern:
    return re.compile(r"^(?:" + "|".join(CONNECTIVES[k] for k in kinds) + r")(?![\w-])")


CONNECTIVE_RE = _connective_rx(CONNECTIVES)
# A paragraph rarely opens on a contrast, a consequence or an addition: the link sits inside the paragraph.
PAR_OPEN_CONNECTIVE_RE = _connective_rx(("contrast", "consequence", "addition"))
ADDITIVE_RE = _connective_rx(("addition",))


def _isolate_lists(text: str) -> str:
    """Put each outermost list environment in a block of its own, with no blank line inside it, so the
    prose around a list is read the same way whether or not blank lines separate it from the list."""
    out, depth, start, last = [], 0, 0, 0
    for m in re.finditer(r"\\(begin|end)\s*\{" + LIST_ENVS + r"\}", text):
        if m.group(1) == "begin":
            start = m.start() if depth == 0 else start
            depth += 1
        elif depth:
            depth -= 1
            if depth == 0:
                out += [text[last:start], "\n\n" + re.sub(r"\n\s*\n", "\n", text[start:m.end()]) + "\n\n"]
                last = m.end()
    return "".join(out) + text[last:]


def _lead(sentence: str) -> str:
    """The sentence start, with whitespace (line breaks too) normalized and opening brackets dropped."""
    return re.sub(r"\s+", " ", sentence).strip().lstrip("([{\"'`").lstrip()


ROADMAP_RE = re.compile(r"(?:rest|remainder) of (?:the|this) (?:paper|article)|organi[sz]ed as follows|"
                        r"(?:paper|article) is (?:organi[sz]ed|structured)|we conclude (?:in|with) Section|"
                        r"\b(?:In|Then,? in|Finally,? in) Section\s+1,? we\b|"
                        r"\bSection\s+1 (?:presents|introduces|describes|contains|concludes|develops|studies|gives|"
                        r"discusses|provides|reports|is devoted|collects|illustrates|extends)", re.I)
SHORT_BLOCK = 6       # a block of fewer words is a fragment (a label, a stray command), not a paragraph
ABBREV_RE = re.compile(r"(?:\b(?:e\.g|i\.e|et al|cf|vs|resp|Fig|Figs|Eq|Eqs|Sec|Secs|Thm|Lem|Prop|Cor|"
                       r"Def|Assump|Ch|No|approx|ca|etc|Dr|Prof)\.)$")


def _balanced(text: str, i: int) -> int:
    """Index just past the brace group that opens at text[i] == '{' (or i if none)."""
    if i >= len(text) or text[i] != "{":
        return i
    depth = 0
    for j in range(i, len(text)):
        c = text[j]
        if c == "\\":
            continue
        if c == "{" and (j == 0 or text[j - 1] != "\\"):
            depth += 1
        elif c == "}" and (j == 0 or text[j - 1] != "\\"):
            depth -= 1
            if depth == 0:
                return j + 1
    return len(text)


def _strip_cmd_arg(text: str, name: str, repl=None) -> tuple:
    """Remove \\name[...]{...} groups; return (text, list of removed argument contents)."""
    out, got, pos = [], [], 0
    rx = re.compile(r"\\" + name + r"\*?\s*(?:\[[^\]]*\])?\s*(?=\{)")
    for m in rx.finditer(text):
        if m.start() < pos:
            continue
        end = _balanced(text, m.end())
        out.append(text[pos:m.start()])
        arg = text[m.end() + 1:end - 1]
        got.append(arg)
        out.append(repl(arg) if repl else " ")
        pos = end
    out.append(text[pos:])
    return "".join(out), got


def theorem_envs(src: str) -> dict:
    """Environment name -> kind, from \\newtheorem / \\declaretheorem plus common defaults."""
    envs = {}
    for m in re.finditer(r"\\newtheorem\*?\s*\{(\w+)\}\s*(?:\[\w+\])?\s*\{([^}]*)\}", src):
        envs[m.group(1)] = m.group(2).strip().lower()
    for m in re.finditer(r"\\declaretheorem\s*(?:\[[^\]]*name\s*=\s*\{?([^,\]}]+)[^\]]*\])?\s*\{(\w+)\}", src):
        envs[m.group(2)] = (m.group(1) or m.group(2)).strip().lower()
    for d in THEOREM_DEFAULTS:
        envs.setdefault(d, d)
    canon = {"thm": "theorem", "lem": "lemma", "prop": "proposition", "cor": "corollary", "defn": "definition",
             "def": "definition", "assump": "assumption", "rem": "remark", "ex": "example"}
    return {k: canon.get(v, v) for k, v in envs.items()}


def split_main(src: str) -> tuple:
    """(abstract text, main-text body) from a full LaTeX source."""
    m = re.search(r"\\begin\{document\}", src)
    body = src[m.end():] if m else src
    e = re.search(r"\\end\{document\}", body)
    body = body[:e.start()] if e else body
    abstract = ""
    a = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", src, re.S)
    if a:
        abstract = a.group(1)
    else:
        a = re.search(r"\\abstract\s*(?=\{)", src)
        if a:
            abstract = src[a.end() + 1:_balanced(src, a.end()) - 1]
    body = re.sub(r"\\begin\{abstract\}.*?\\end\{abstract\}", " ", body, flags=re.S)
    if not a or not re.search(r"\\begin\{abstract\}", src):
        body, _ = _strip_cmd_arg(body, "abstract")
    for name in ("title", "author", "thanks", "date", "keywords", "address", "affiliation", "email", "runtitle",
                 "runauthor", "maketitle"):
        body, _ = _strip_cmd_arg(body, name)
    body = re.sub(r"\\begin\{(?:keyword|keywords|frontmatter|titlepage)\}|\\end\{(?:keyword|keywords|frontmatter|titlepage)\}"
                  r"|\\maketitle|\\tableofcontents", " ", body)
    cut = [mm.start() for rx in END_OF_MAIN for mm in [re.search(rx, body)] if mm]
    if cut:
        body = body[:min(cut)]
    return abstract, body


def display_token(content: str) -> str:
    """' XD ' for a display, ' XD. ' when the display ends its sentence (the period sits inside it)."""
    tail = re.sub(r"\\(?:label|tag)\*?\s*\{[^}]*\}|\\(?:nonumber|notag)\b|\\[,;!: ]|\\quad|\\qquad|\\\\|\s", "",
                  content)
    return " XD. " if re.search(r"[.?!]\}*$", tail) else " XD "


def clean_prose(text: str, counts: Optional[dict] = None) -> str:
    """LaTeX prose -> plain words. Inline math becomes 'X', citations 'C', references '1'."""
    c = counts if counts is not None else {}
    text, fn = _strip_cmd_arg(text, "footnote")
    c["footnotes"] = c.get("footnotes", 0) + len(fn)
    c["emphasis"] = c.get("emphasis", 0) + len(re.findall(r"\\(?:emph|textbf|textit|bf|it|em)\b", text))
    c["emdash"] = c.get("emdash", 0) + len(re.findall(r"---|\u2014", text))
    text = re.sub(r"\\(?:[Cc]ite[a-z]*|[Cc]itep|[Cc]itet|citealp|citealt|citeauthor|citeyear|citeyearpar)\*?"
                  r"(?:\s*\[[^\]]*\]){0,2}\s*\{[^}]*\}", " C ", text)
    text = re.sub(r"\\(?:[cC]?ref|eqref|autoref|nameref|pageref|vref|labelcref)\*?\s*\{[^}]*\}", " 1 ", text)
    text = re.sub(r"\\label\s*\{[^}]*\}", " ", text)
    text = re.sub(r"\$\$(.*?)\$\$|\\\[(.*?)\\\]", lambda m: display_token(m.group(1) or m.group(2) or ""), text,
                  flags=re.S)
    text = re.sub(r"\\begin\{math\}.*?\\end\{math\}", " X ", text, flags=re.S)
    text = re.sub(r"\\begin\s*\{" + LIST_ENVS + r"\}", " XD ", text)
    text = re.sub(r"\\(?:begin|end)\s*\{[^}]*\}", " ", text)
    text = re.sub(r"\$(?:\\\$|[^$])+\$|\\\(.*?\\\)", " X ", text, flags=re.S)
    text = re.sub(r"\\(?:emph|textbf|textit|textsc|textrm|textsf|texttt|text|mbox|hbox|underline|uline)\s*\{([^{}]*)\}",
                  r"\1", text)
    text = re.sub(r"\\(?:item)\s*(?:\[[^\]]*\])?", " ", text)
    text = re.sub(r"\\[a-zA-Z@]+\*?(?:\s*\[[^\]]*\])?", " ", text)
    text = text.replace("~", " ").replace("``", '"').replace("''", '"')
    text = text.translate({0x201C: '"', 0x201D: '"', 0x2018: "'", 0x2019: "'"})
    text = re.sub(r"\\[,;:!\\ ]", " ", text)
    text = re.sub(r"[{}]", "", text)
    return text


def sentences(par: str) -> list:
    out = []
    for piece in re.split(r"(?:(?<=[.?!])|(?<=[.?!][\"')\]])|(?<=[.?!][\"')\]]{2})|(?<=[.?!][\"')\]]{3}))"
                          r"\s+(?=[A-Z(\[\"'`0-9])", par.strip()):
        if out and ABBREV_RE.search(out[-1].rstrip("\"')]")):
            out[-1] += " " + piece
        elif piece.strip():
            out.append(piece.strip())
    return out


def words(s: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-]*", s))


def _q(xs: list, p: float) -> Optional[float]:
    if not xs:
        return None
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 2)


def profile(main: Path) -> dict:
    src = read_tex_source(main)
    envs = theorem_envs(src)
    abstract, body = split_main(src)
    counts: dict = {}

    # Sections (the text before the first \section counts with the introduction).
    heads = [(m.start(), "") for m in re.finditer(r"\\section\*?\s*(?:\[[^\]]*\])?\s*\{", body)]
    titles = []
    for start, _ in heads:
        b0 = body.index("{", start)
        titles.append(clean_prose(body[b0 + 1:_balanced(body, b0) - 1]).strip())
    bounds = [h[0] for h in heads] + [len(body)]
    parts = [body[bounds[i]:bounds[i + 1]] for i in range(len(heads))] or [body]
    skip = [i > 0 and bool(PROOF_SECTION_RE.match(t)) for i, t in enumerate(titles)] or [False]
    if heads and words(clean_prose(body[:heads[0][0]])) > 40:
        parts[0] = body[:heads[0][0]] + parts[0]
    subsections = len(re.findall(r"\\subsection\*?\s*(?:\[[^\]]*\])?\s*\{", body))

    names = "|".join(sorted(map(re.escape, envs), key=len, reverse=True))
    env_rx = re.compile(r"\\begin\{(" + names + r")\*?\}(.*?)\\end\{\1\*?\}", re.S)
    units, commentary = [], []
    para_sents, para_words, sent_words, prose, one_sentence = [], [], [], [], []
    prose_colons = 0
    inner_conn, open_conn, additive, link_words = [], [], 0, 0
    lists = intro_lists = 0
    caption_words, proof_words, n_proofs, n_figs, n_tabs, displays = [], 0, 0, 0, 0, 0
    for si, part in enumerate(parts):
        if skip[si]:
            n_proofs += 1
            proof_words += words(clean_prose(part))
            continue
        # A footnote's lists, paragraph breaks and words are not main-text prose; the emptied command
        # keeps the footnote count.
        part = _strip_cmd_arg(part, "footnote", lambda _: "\\footnote{}")[0]
        n_figs += len(re.findall(r"\\begin\{figure\*?\}", part))
        n_tabs += len(re.findall(r"\\begin\{table\*?\}", part))
        for cap in _strip_cmd_arg(part, "caption")[1]:
            caption_words.append(words(clean_prose(cap)))
        part = re.sub(r"\\begin\{(" + FLOAT_ENVS + r")\}.*?\\end\{\1\}", "\n\n", part, flags=re.S)
        for pm in re.finditer(r"\\begin\{proof\}(.*?)\\end\{proof\}", part, re.S):
            n_proofs += 1
            proof_words += words(clean_prose(pm.group(1)))
        part = re.sub(r"\\begin\{proof\}.*?\\end\{proof\}", "\n\n\x00PROOF\x00\n\n", part, flags=re.S)
        displays += len(re.findall(r"\\begin\{" + DISPLAY_ENVS + r"\}|\\\[", part)) + len(re.findall(r"\$\$", part)) // 2
        part = re.sub(r"\\begin\{(" + DISPLAY_ENVS + r")\}(.*?)\\end\{\1\}", lambda m: display_token(m.group(2)),
                      part, flags=re.S)
        # Theorem-like units: recorded, replaced by a marker so the following prose can be read.
        bodies = []

        def unit(m):
            units.append(envs[m.group(1)])
            bodies.append(m.group(2))
            return f"\n\n\x00UNIT:{envs[m.group(1)]}:{len(bodies) - 1}\x00\n\n"
        part = env_rx.sub(unit, part)
        nlist = len(re.findall(LIST_BEGIN, part))
        lists += nlist
        if si == 0:
            intro_lists = nlist
        part = re.sub(r"\\(?:sub)*section\*?\s*(?:\[[^\]]*\])?\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "\n\n\x00HEAD\x00\n\n", part)
        part = re.sub(r"\\paragraph\*?\s*\{([^{}]*)\}", r"\1. ", part)
        part = re.sub(r"\\par\b", "\n\n", part)
        part = _isolate_lists(part)
        blocks = [b for b in re.split(r"\n\s*\n", part) if b.strip()]
        pending = None
        sec_words = 0
        marker_rx = re.compile(r"\s*\x00(UNIT:([\w ]+):(\d+)|PROOF|HEAD)\x00\s*")
        for bi, blk in enumerate(blocks):
            marker = marker_rx.fullmatch(blk)
            if marker:
                kind = marker.group(2)
                if pending is not None and (marker.group(1) == "PROOF" or kind in MAIN_RESULT_KINDS):
                    continue        # a proof, or the next result of a group, before the reading
                if pending is not None:
                    # A remark that directly follows a result is its commentary.
                    if kind in ("remark", "discussion", "comment"):
                        commentary.append(len([s for s in sentences(clean_prose(bodies[int(marker.group(3))]))
                                               if words(s) >= 3]))
                        pending = None
                        continue
                    commentary.append(0)
                pending = kind if kind in MAIN_RESULT_KINDS else None
                continue
            txt = clean_prose(blk, counts)
            prose_colons += len(re.findall(r":\s+(?!XD?\b)[A-Za-z]", txt))
            ss = [s for s in sentences(txt) if words(s) >= 3]
            if not ss:
                continue
            if pending is not None:
                commentary.append(len(ss))
                pending = None
            if words(txt) < SHORT_BLOCK:
                continue
            if re.search(LIST_BEGIN, blk):
                prose.append(txt)
                sec_words += words(txt)
                continue
            para_sents.append(len(ss))
            # Position is fixed before short fragments are dropped, so "Bias dominates. However, ..."
            # keeps However inside the paragraph.
            raw = sentences(txt)
            open_conn.append(bool(PAR_OPEN_CONNECTIVE_RE.match(_lead(raw[0]))))
            inner_conn += [bool(CONNECTIVE_RE.match(_lead(x))) for x in raw[1:] if words(x) >= 3]
            additive += sum(bool(ADDITIVE_RE.match(_lead(x))) for x in ss)
            link_words += words(txt)
            if len(ss) == 1:
                nxt = blocks[bi + 1] if bi + 1 < len(blocks) else ""
                # A lead-in introduces a display, a result or a proof that follows it.
                lead_in = (bool(re.search(r"\bXD\W*$", txt)) or bool(re.match(r"\s*\x00(?:UNIT|PROOF)", nxt))
                           or bool(re.match(r"\s*" + LIST_BEGIN, nxt))
                           or bool(re.fullmatch(r"\W*XD\W*", clean_prose(nxt).strip())))
                one_sentence.append(not lead_in)
            para_words.append(words(txt))
            sent_words += [words(s) for s in ss]
            prose.append(txt)
            sec_words += words(txt)
        if pending is not None:
            commentary.append(0)
        if si == 0:
            intro_words = sec_words
            intro_text = " ".join(prose)
            intro_pars = len(para_sents)
    all_text = " ".join(prose)
    w = max(words(all_text), 1)
    all_sents = [s for p in prose for s in sentences(p) if words(s) >= 3]
    per_k = lambda n: round(1000 * n / w, 2)  # noqa: E731
    prose_only = re.sub(r"\bXD?\b", " ", all_text)
    intro_sents = sentences(intro_text) if heads else []
    kinds = {}
    for k in units:
        kinds[k] = kinds.get(k, 0) + 1
    return {
        "script_version": SCRIPT_VERSION,
        "file": main.name,
        "abstract_words": words(clean_prose(abstract)),
        "intro_words": intro_words if heads else words(all_text),
        "intro_paragraphs": intro_pars if heads else len(para_sents),
        "intro_has_list": bool(intro_lists),
        "intro_has_roadmap": bool(any(ROADMAP_RE.search(s) for s in intro_sents)),
        "main_prose_words": w,
        "sections": len(heads) - sum(skip[:len(heads)]),
        "subsections": subsections,
        "section_titles": titles,
        "para_sentences_median": _q(para_sents, .5),
        "para_sentences_p90": _q(para_sents, .9),
        "para_words_median": _q(para_words, .5),
        "sent_words_median": _q(sent_words, .5),
        "sent_words_p90": _q(sent_words, .9),
        "sent_over_35_share": round(sum(x > 35 for x in sent_words) / max(len(sent_words), 1), 3),
        "main_results": sum(kinds.get(k, 0) for k in MAIN_RESULT_KINDS),
        "units_by_kind": kinds,
        "commentary_sentences_median": _q(commentary, .5),
        "commentary_zero_share": round(sum(x == 0 for x in commentary) / len(commentary), 3) if commentary else None,
        "main_text_proofs": n_proofs,
        "main_text_proof_words": proof_words,
        "figures": n_figs,
        "tables": n_tabs,
        "caption_words_median": _q(caption_words, .5),
        "displays_per_1000": per_k(displays),
        "we_per_1000": per_k(len(re.findall(r"\b(?:we|We|our|Our|us)\b", prose_only))),
        "hedges_per_1000": per_k(len(HEDGE_RE.findall(prose_only))),
        "hype_per_1000": per_k(len(HYPE_RE.findall(prose_only))),
        "filler_per_1000": per_k(len(FILLER_RE.findall(prose_only))),
        "note_that_per_1000": per_k(len(re.findall(r"\b[Nn]ote that\b", prose_only))),
        # A prose colon is followed by words, not by a display, a list or the end of the paragraph.
        "prose_colons_per_1000": per_k(prose_colons),
        # A parenthetical aside holds four or more words of prose (labels, references, math and
        # short qualifiers are excluded).
        "paren_asides_per_1000": per_k(sum(1 for g in re.findall(r"\(([^()]*)\)", prose_only)
                                           if len(re.findall(r"[A-Za-z]{2,}", g)) >= 4)),
        # One-sentence paragraphs that are not lead-ins to a display, a result or a proof.
        "para_one_sentence_share": round(sum(one_sentence) / max(len(para_sents), 1), 3),
        "intensifiers_per_1000": per_k(len(INTENSIFIER_RE.findall(prose_only))),
        "in_this_section_openers": sum(bool(THIS_SECTION_RE.match(s)) for s in all_sents),
        "emdash_per_1000": per_k(counts.get("emdash", 0)),
        "semicolons_per_1000": per_k(prose_only.count(";")),
        "colons_per_1000": per_k(prose_only.count(":")),
        "parens_per_1000": per_k(prose_only.count("(")),
        "emphasis_per_1000": per_k(counts.get("emphasis", 0)),
        "footnotes": counts.get("footnotes", 0),
        "lists": lists,
        # Share of sentences after the first in a paragraph that open with a logical connective.
        "connective_share_inner": round(sum(inner_conn) / len(inner_conn), 3) if inner_conn else None,
        # Share of paragraphs whose first sentence opens with a contrast, consequence or addition.
        "connective_share_par_open": round(sum(open_conn) / len(open_conn), 3) if open_conn else None,
        # Additive connectives per 1000 words of paragraph prose (the population of the two shares).
        "additive_per_1000": round(1000 * additive / link_words, 2) if link_words else None,
    }


# Metrics with a band; the others are reported as INFO only.
BANDED = ["abstract_words", "intro_words", "intro_paragraphs", "main_prose_words", "sections",
          "para_sentences_median", "para_sentences_p90", "para_words_median", "sent_words_median",
          "sent_words_p90", "sent_over_35_share", "main_results", "commentary_sentences_median",
          "displays_per_1000", "we_per_1000", "hedges_per_1000", "hype_per_1000", "intensifiers_per_1000",
          "in_this_section_openers", "emdash_per_1000", "semicolons_per_1000", "filler_per_1000",
          "note_that_per_1000", "prose_colons_per_1000", "paren_asides_per_1000", "para_one_sentence_share",
          "colons_per_1000", "parens_per_1000", "emphasis_per_1000", "footnotes", "lists",
          "connective_share_inner", "connective_share_par_open", "additive_per_1000", "caption_words_median"]


# Counts of habits where a low value is never a concern: only the upper end of the band is checked.
UPPER_ONLY = {"sent_words_p90", "sent_over_35_share", "hedges_per_1000", "hype_per_1000", "intensifiers_per_1000",
              "in_this_section_openers", "emdash_per_1000", "semicolons_per_1000", "filler_per_1000",
              "note_that_per_1000", "prose_colons_per_1000", "paren_asides_per_1000", "para_one_sentence_share",
              "colons_per_1000", "parens_per_1000", "emphasis_per_1000", "footnotes", "lists",
              "connective_share_par_open", "additive_per_1000"}
# Length and structure differ by venue (Biometrika is much shorter), so these also get a per-venue range.
VENUE_METRICS = ["abstract_words", "intro_words", "main_prose_words", "sections", "main_results",
                 "para_sentences_median"]
VENUES = {"aos": "AoS", "annals": "AoS", "jrssb": "JRSS-B", "jrss-b": "JRSS-B", "jasa": "JASA",
          "biometrika": "Biometrika"}


def venue_family(venue: Optional[str]) -> str:
    """Normalize a venue name: 'JASA T&M', 'jasa' and 'JASA ACS' -> 'JASA'; '' if unknown."""
    head = (venue or "").strip().split()
    return VENUES.get(head[0].lower(), "") if head else ""


def build_bands(profiles: list) -> dict:
    bands = {"script_version": SCRIPT_VERSION, "n_papers": len(profiles),
             "papers": [{k: p.get(k) for k in ("key", "arxiv", "venue", "year", "type", "file")} for p in profiles],
             "metrics": {}}
    for m in BANDED:
        xs = [p[m] for p in profiles if isinstance(p.get(m), (int, float)) and not isinstance(p.get(m), bool)]
        if xs:
            bands["metrics"][m] = {"p10": _q(xs, .1), "median": _q(xs, .5), "p90": _q(xs, .9), "n": len(xs)}
    # intro_has_roadmap stays in the profile but gets no band: outlines take too many forms
    # (a subsection, an enumerated list, pointers inside the contributions) for a regex.
    for b in ("intro_has_list",):
        xs = [p[b] for p in profiles if b in p]
        bands["metrics"][b] = {"share_true": round(sum(xs) / len(xs), 3) if xs else None, "n": len(xs)}
    by_venue = {}
    for p in profiles:
        by_venue.setdefault(venue_family(p.get("venue", "")), []).append(p)
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)  # noqa: E731
    bands["by_venue"] = {}
    for v, ps in sorted(by_venue.items()):
        if not v:
            continue
        bands["by_venue"][v] = {}
        for m in VENUE_METRICS:
            xs = [q[m] for q in ps if num(q.get(m))]
            if xs:
                bands["by_venue"][v][m] = {"min": min(xs), "max": max(xs), "n": len(xs)}
    return bands


def bands_problem(bands) -> Optional[str]:
    """None if the bands table has every field compare() and the report use, else a description."""
    if not isinstance(bands, dict) or not isinstance(bands.get("metrics"), dict) or not bands["metrics"]:
        return "no 'metrics' table"
    if not isinstance(bands.get("n_papers"), int):
        return "no 'n_papers'"
    for m, b in bands["metrics"].items():
        if not isinstance(b, dict) or "n" not in b:
            return f"metric {m!r} is incomplete"
        if "share_true" not in b and not all(isinstance(b.get(k), (int, float)) for k in ("p10", "median", "p90")):
            return f"metric {m!r} lacks p10/median/p90"
    by_venue = bands.get("by_venue", {})
    if not isinstance(by_venue, dict):
        return "'by_venue' is not a table"
    for v, ranges in by_venue.items():
        if not isinstance(ranges, dict):
            return f"venue {v!r} is not a table"
        for m, r in ranges.items():
            if not isinstance(r, dict) or not all(isinstance(r.get(k), (int, float)) for k in ("min", "max", "n")):
                return f"venue {v!r} metric {m!r} lacks min/max/n"
    return None


def compare(prof: dict, bands: dict, venue: str | None = None) -> list:
    """Rows (status, metric, message). A value is a CANDIDATE when it lies outside the exemplar 10-90%
    band (above it only, for UPPER_ONLY habits). With a venue, a length metric is judged against
    that venue's observed range instead, and the pooled position is reported alongside."""
    vname = venue_family(venue)
    vb = bands.get("by_venue", {}).get(vname, {})
    out = []
    for m, band in bands["metrics"].items():
        v = prof.get(m)
        if "share_true" in band:
            share = band.get("share_true")
            share = f"{share:.0%}" if isinstance(share, (int, float)) else "n/a"
            out.append(("INFO", m, f"{m} = {v}; exemplars: {share} of {band['n']} papers"))
            continue
        if v is None:
            continue
        lo, hi = band["p10"], band["p90"]
        outside = v > hi or (v < lo and m not in UPPER_ONLY)
        msg = f"{m} = {v}; exemplars median {band['median']}, 10-90% range [{lo}, {hi}]"
        if m in vb:
            r = vb[m]
            pooled = "inside" if lo <= v <= hi else ("below" if v < lo else "above")
            msg += f" ({pooled}); {vname} range [{r['min']}, {r['max']}] (n={r['n']})"
            outside = not (r["min"] <= v <= r["max"])
        out.append(("CANDIDATE" if outside else "INFO", m, msg))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--main", type=Path)
    ap.add_argument("--json-out", type=Path)
    ap.add_argument("--bands", type=Path)
    ap.add_argument("--build-bands", nargs="+", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--venue", help="AoS, JRSS-B, JASA or Biometrika: also compare length with that venue")
    a = ap.parse_args(argv)
    if a.build_bands:
        profs = [json.loads(p.read_text(encoding="utf-8")) for p in a.build_bands]
        bands = build_bands(profs)
        text = json.dumps(bands, indent=1, ensure_ascii=False)
        (a.out.write_text(text, encoding="utf-8") if a.out else print(text))
        return 0
    if not a.main or not a.main.exists():
        print("error: --main FILE is required and must exist", file=sys.stderr)
        return 2
    prof = profile(a.main)
    if a.json_out:
        a.json_out.write_text(json.dumps(prof, indent=1, ensure_ascii=False), encoding="utf-8")
    if a.bands:
        try:
            bands = json.loads(a.bands.read_text(encoding="utf-8"))
            problem = bands_problem(bands)
            if problem:
                raise ValueError(problem)
        except (OSError, ValueError) as exc:
            print(f"error: unusable --bands file: {exc}", file=sys.stderr)
            return 2
        if a.venue and not venue_family(a.venue):
            print(f"error: unknown --venue {a.venue!r}; use AoS, JRSS-B, JASA or Biometrika, or omit --venue "
                  "for the pooled comparison", file=sys.stderr)
            return 2
        rows = compare(prof, bands, a.venue)
        n_c = sum(r[0] == "CANDIDATE" for r in rows)
        print(f"# Prose metrics vs {bands['n_papers']} Big Four exemplars (script {SCRIPT_VERSION})\n")
        print(f"CANDIDATE {n_c}  INFO {len(rows) - n_c}\n")
        for status, _, msg in sorted(rows, key=lambda r: r[0] != "CANDIDATE"):
            print(f"- [{status}] {msg}")
        print("\nOutside the exemplar range is a signal to look at, not a rule. Submission caps (for example"
              " the 200-word JASA abstract) are checked by latex_audit.py, not here.")
    elif not a.json_out:
        print(json.dumps(prof, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
