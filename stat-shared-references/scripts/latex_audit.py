"""
latex_audit.py — mechanical LaTeX audit for statistics manuscripts.

Authoritative only for mechanical checks (refs, cites, images, template
conformance, abstract word count, compile-log warnings, cross-file leaks).
Heuristic checks (citation worklist flags, AI-tell and defensive-prose
review cues) emit CANDIDATE findings only and never affect the exit code.

Usage
-----
    python latex_audit.py \\
        --main main.tex \\
        --supplement supplement.tex \\
        --supplement-mode separate-self-contained \\
        --venue jasa \\
        --compile auto \\
        --json-out audit/latex_audit.json \\
        --md-out audit/LATEX_AUDIT_REPORT.md

Exit codes
----------
    0 : no mechanical FAIL findings
    1 : at least one mechanical FAIL finding
    2 : invocation or runtime error

Design
------
Findings are split into two kinds:

    mechanical  : PASS / FAIL / WARN / INFO   (affects exit code)
    heuristic   : CANDIDATE / REVIEW           (never affects exit code)

Run `--help` for the full CLI.

Versioning
----------
This script's behavior is pinned by `SCRIPT_VERSION` below.
The rule data lives in `latex_audit_rules.py`; its digest is emitted at run
time as `rules_digest`. The two together pin provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

# Local import (data-only rules module).
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import latex_audit_rules as rules  # noqa: E402

# 1.1.0: \bibitem / .bbl keys; 1.2.0: every \bibliography file, \nocite;
# 1.3.0: the full natbib \cite family (\citealp, \citeauthor, \Citet, ...);
# 1.4.0: AI-tell review cues (em-dashes past one, empty connectives, watchwords)
# 1.5.0: defensive-prose review cues (defensive_*)
SCRIPT_VERSION = "1.5.0"


# ---------------------------------------------------------------------------
# Finding dataclasses
# ---------------------------------------------------------------------------

@dataclass
class Finding:
    id: str
    kind: str  # "mechanical" or "heuristic"
    status: str  # mechanical: PASS|FAIL|WARN|INFO  heuristic: CANDIDATE|REVIEW
    severity: str  # CRITICAL|HIGH|MEDIUM|LOW|REVIEW
    message: str
    evidence: dict = field(default_factory=dict)
    fix_hint: Optional[str] = None
    review_question: Optional[str] = None


def is_mechanical_fail(f: Finding) -> bool:
    return f.kind == "mechanical" and f.status == "FAIL"


# ---------------------------------------------------------------------------
# LaTeX scanning utilities
# ---------------------------------------------------------------------------

# Strip line comments (% to EOL) but preserve escaped \%.
_COMMENT_RE = re.compile(r"(?<!\\)%.*?$", re.MULTILINE)


_INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")


def read_tex_source(path: Path, _seen: Optional[set] = None) -> str:
    """Read a .tex file, strip line comments, and inline \\input{...} / \\include{...}.

    Following inputs is necessary to see all \\label, \\ref, \\cite, and
    \\includegraphics in the compilation unit, not just those in the root file.

    Cycles are guarded by `_seen`. Missing inputs are silently elided (a
    separate check could flag them, but here we focus on cross-checks).
    """
    if _seen is None:
        _seen = set()
    if not path.exists():
        return ""
    resolved = path.resolve()
    if resolved in _seen:
        return ""
    _seen.add(resolved)
    text = path.read_text(encoding="utf-8", errors="replace")
    text = _COMMENT_RE.sub("", text)

    def _resolve_input(match: re.Match) -> str:
        cand = _input_path(path, match.group(1).strip())
        return "\n" + read_tex_source(cand, _seen) + "\n" if cand else ""  # elide missing

    return _INPUT_RE.sub(_resolve_input, text)


def _input_path(path: Path, sub_name: str) -> Optional[Path]:
    """Resolve an \\input target; LaTeX \\input may omit the .tex extension."""
    candidates = [path.parent / sub_name]
    if not sub_name.endswith(".tex"):
        candidates.append(path.parent / (sub_name + ".tex"))
    return next((c for c in candidates if c.exists()), None)


def find_labels(source: str) -> list[tuple[str, int]]:
    """Return list of (label_name, line_number) defined via \\label{...}."""
    out = []
    for m in re.finditer(r"\\label\{([^}]+)\}", source):
        line = source[: m.start()].count("\n") + 1
        out.append((m.group(1), line))
    return out


def find_refs(source: str) -> list[tuple[str, int]]:
    """Return list of (ref_target, line_number) used via \\ref{}, \\eqref{}, \\cref{}, \\autoref{}."""
    out = []
    for m in re.finditer(r"\\(?:eq|auto|c|C|name|page)?ref\{([^}]+)\}", source):
        line = source[: m.start()].count("\n") + 1
        out.append((m.group(1), line))
    return out


# The natbib commands that take citation keys: \cite, \citet, \citep, \citealt,
# \citealp, \citeauthor, \citefullauthor, \citeyear, \citeyearpar, \citenum,
# \citetalias, \citepalias, and the capitalized \Citet, \Citep, \Citealt,
# \Citealp, \Citeauthor; each with an optional * and up to two [..] arguments.
# \citetext takes free text, not keys, and does not match.
_CITE_RE = re.compile(
    r"\\(?:cite(?:t|p|alt|alp|author|fullauthor|year|yearpar|num|talias|palias)?"
    r"|Cite(?:t|p|alt|alp|author))"
    r"\*?\s*(?:\[[^\]]*\]\s*)*\{([^}]+)\}"
)


def find_cites(source: str) -> list[tuple[str, int]]:
    """Return list of (citation_key, line_number) from the natbib \\cite family.

    Handles comma-separated keys: \\cite{a, b, c} → three entries.
    """
    out = []
    for m in _CITE_RE.finditer(source):
        line = source[: m.start()].count("\n") + 1
        for raw_key in m.group(1).split(","):
            key = raw_key.strip()
            if key:
                out.append((key, line))
    return out


def find_nocites(source: str) -> list[tuple[str, int]]:
    """Return (key, line_number) from \\nocite{}; the key "*" means every entry."""
    out = []
    for m in re.finditer(r"\\nocite\{([^}]+)\}", source):
        line = source[: m.start()].count("\n") + 1
        out.extend((k.strip(), line) for k in m.group(1).split(",") if k.strip())
    return out


def find_includegraphics(source: str) -> list[tuple[str, int]]:
    """Return list of (image_path, line_number) from \\includegraphics."""
    out = []
    for m in re.finditer(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", source):
        line = source[: m.start()].count("\n") + 1
        out.append((m.group(1), line))
    return out


def find_plain_cites(source: str) -> list[tuple[str, int]]:
    """Find plain \\cite{} usage (not natbib \\citet/\\citep). Used for citation policy."""
    out = []
    for m in re.finditer(r"\\cite\{[^}]+\}", source):
        line = source[: m.start()].count("\n") + 1
        out.append((m.group(0), line))
    return out


# ---------------------------------------------------------------------------
# BibTeX scanning
# ---------------------------------------------------------------------------

_BIB_ENTRY_RE = re.compile(
    r"@(?P<type>[a-zA-Z]+)\s*\{\s*(?P<key>[^,]+),(?P<body>.*?)\n\s*\}",
    re.DOTALL,
)
_BIB_FIELD_RE = re.compile(r"(\w+)\s*=\s*[\{\"]", re.IGNORECASE)
# Field = value, capturing the value (braced, quoted, or bare).
_BIB_FIELD_KV_RE = re.compile(
    r'(\w+)\s*=\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|"([^"]*)"|([^,\n}]+))',
    re.IGNORECASE | re.DOTALL,
)


def parse_bib(path: Path) -> dict[str, dict]:
    """Parse a .bib file into {key: {"type": str, "fields": set[str], "values": dict}}.

    "values" maps field name (lower) to its raw value; used by the citation
    worklist for preprint and year-sanity signals. Backward compatible: the
    "type" and "fields" keys are unchanged.
    """
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    entries = {}
    for m in _BIB_ENTRY_RE.finditer(text):
        key = m.group("key").strip()
        body = m.group("body")
        fields = {fm.group(1).lower() for fm in _BIB_FIELD_RE.finditer(body)}
        values = {}
        for fm in _BIB_FIELD_KV_RE.finditer(body):
            name = fm.group(1).lower()
            val = (fm.group(2) or fm.group(3) or fm.group(4) or "").strip()
            values[name] = val
        entries[key] = {"type": m.group("type").lower(), "fields": fields, "values": values}
    return entries


_BIBITEM_RE = re.compile(r"\\bibitem(?![A-Za-z@])")


def find_bibitems(source: str) -> list[tuple[str, int]]:
    """Return (key, line_number) for each \\bibitem[label]{key} or \\bibitem{key}.

    Covers inline thebibliography blocks and compiled .bbl files. The optional
    label may nest braces and wrap lines (natbib's
    \\bibitem[{Fan and Li(2001{\\natexlab{a}})}]{fan2001a}), so it is scanned
    with a brace counter rather than a regex.
    """
    out = []
    n = len(source)
    for m in _BIBITEM_RE.finditer(source):
        i = m.end()
        while i < n and source[i].isspace():
            i += 1
        if i < n and source[i] == "[":
            depth, i = 0, i + 1
            while i < n and not (source[i] == "]" and depth == 0):
                if source[i] == "\\":
                    i += 2
                    continue
                if source[i] == "{":
                    depth += 1
                elif source[i] == "}":
                    depth = max(depth - 1, 0)
                i += 1
            i += 1
            while i < n and source[i].isspace():
                i += 1
        if i < n and source[i] == "{":
            end = source.find("}", i + 1)
            key = source[i + 1:end].strip() if end != -1 else ""
            if key:
                out.append((key, source[: m.start()].count("\n") + 1))
    return out


def parse_bibs(paths: list[Path]) -> dict[str, dict]:
    """Merge several .bib files; like BibTeX, the first definition of a key wins.

    Each entry also records the "file" it came from.
    """
    merged: dict[str, dict] = {}
    for path in paths:
        for key, entry in parse_bib(path).items():
            merged.setdefault(key, {**entry, "file": str(path)})
    return merged


def bib_key_files(paths: list[Path]) -> dict[str, list[str]]:
    """Map each bib key to the file of every definition, in order (repeats kept)."""
    out: dict[str, list[str]] = {}
    for path in paths:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for m in _BIB_ENTRY_RE.finditer(text):
            out.setdefault(m.group("key").strip(), []).append(str(path))
    return out


def find_duplicate_bib_keys(path: Path) -> list[str]:
    """Return bib keys defined more than once (parse_bib collapses them silently)."""
    return sorted(k for k, files in bib_key_files([path]).items() if len(files) > 1)


# ---------------------------------------------------------------------------
# Abstract extraction
# ---------------------------------------------------------------------------

_ABSTRACT_RE = re.compile(
    r"\\begin\{abstract\}(.*?)\\end\{abstract\}", re.DOTALL
)


def extract_abstract(source: str) -> Optional[str]:
    m = _ABSTRACT_RE.search(source)
    if not m:
        return None
    return m.group(1)


def count_abstract_words(abstract: str) -> int:
    """Count words in an abstract, stripping LaTeX commands and math.

    Heuristic but mechanical: drops $...$ and $$...$$ math, drops \\command,
    drops braces, then splits on whitespace.
    """
    text = re.sub(r"\$\$.*?\$\$", " MATH ", abstract, flags=re.DOTALL)
    text = re.sub(r"\$[^$]*\$", " MATH ", text)
    text = re.sub(r"\\[a-zA-Z]+\*?", " ", text)
    text = re.sub(r"[{}]", " ", text)
    return len([w for w in text.split() if w.strip()])


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def check_ref_label_consistency(
    main_source: str,
    supplement_source: str,
    main_path: Path,
    supplement_path: Optional[Path],
    supplement_mode: str,
) -> list[Finding]:
    """Check \\ref{} resolves to a \\label{} in the same compilation unit.

    For separate-self-contained supplement mode, also detect cross-file leaks:
    the supplement uses \\ref{key} where key is defined only in main, or vice
    versa.
    """
    findings = []

    main_labels = {name for name, _ in find_labels(main_source)}
    main_refs = find_refs(main_source)
    supp_labels = {name for name, _ in find_labels(supplement_source)} if supplement_source else set()
    supp_refs = find_refs(supplement_source) if supplement_source else []

    # Main paper internal consistency.
    for target, line in main_refs:
        if target in main_labels:
            continue
        # In linked-appendix mode, allow main → supplement.
        if supplement_mode == "linked-appendix" and target in supp_labels:
            findings.append(Finding(
                id="ref_resolved_via_supplement",
                kind="mechanical",
                status="INFO",
                severity="LOW",
                message=f"Main \\ref{{{target}}} resolves only via supplement (linked-appendix mode).",
                evidence={"file": str(main_path), "line": line, "target": target},
            ))
            continue
        if supplement_mode == "separate-self-contained" and target in supp_labels:
            findings.append(Finding(
                id="cross_file_ref_main_to_supplement",
                kind="mechanical",
                status="FAIL",
                severity="HIGH",
                message=(
                    f"Main paper uses \\ref{{{target}}} but the label is "
                    f"defined only in the supplement; this resolves to '??' "
                    f"when the main paper compiles standalone."
                ),
                evidence={"file": str(main_path), "line": line, "target": target},
                fix_hint="Replace with a textual reference (e.g., 'Section S.2 of the Supplement').",
            ))
            continue
        findings.append(Finding(
            id="undefined_ref",
            kind="mechanical",
            status="FAIL",
            severity="HIGH",
            message=f"\\ref{{{target}}} has no matching \\label.",
            evidence={"file": str(main_path), "line": line, "target": target},
            fix_hint="Add the \\label or correct the \\ref key.",
        ))

    # Supplement internal consistency.
    if supplement_source and supplement_path is not None:
        for target, line in supp_refs:
            if target in supp_labels:
                continue
            if supplement_mode == "linked-appendix" and target in main_labels:
                continue
            if supplement_mode == "separate-self-contained" and target in main_labels:
                findings.append(Finding(
                    id="cross_file_ref_supplement_to_main",
                    kind="mechanical",
                    status="FAIL",
                    severity="HIGH",
                    message=(
                        f"Supplement uses \\ref{{{target}}} but the label is "
                        f"defined only in the main paper; this resolves to '??' "
                        f"when the supplement compiles standalone (the canonical "
                        f"JASA / AoS / Biometrika / JRSS-B case)."
                    ),
                    evidence={"file": str(supplement_path), "line": line, "target": target},
                    fix_hint=(
                        "Use a textual reference (e.g., 'Theorem 1 of the main paper') "
                        "or restate the theorem in the supplement at the start of its proof."
                    ),
                ))
                continue
            findings.append(Finding(
                id="undefined_ref_supplement",
                kind="mechanical",
                status="FAIL",
                severity="HIGH",
                message=f"Supplement \\ref{{{target}}} has no matching \\label.",
                evidence={"file": str(supplement_path), "line": line, "target": target},
            ))

    return findings


def check_cite_bib_consistency(
    main_source: str,
    supplement_source: str,
    bib_entries: dict,
    main_path: Path,
    supplement_path: Optional[Path],
    main_extra_keys: frozenset = frozenset(),
    supplement_extra_keys: frozenset = frozenset(),
) -> list[Finding]:
    """Cross-check cites against defined keys.

    A key is defined by a .bib entry, or by a \\bibitem / .bbl key passed in
    `main_extra_keys` (for the main file) or `supplement_extra_keys`.
    """
    findings = []
    bib_keys = set(bib_entries.keys())
    main_keys = bib_keys | set(main_extra_keys)
    supplement_keys = bib_keys | set(supplement_extra_keys)
    used_keys: set[str] = set()

    for key, line in find_cites(main_source):
        used_keys.add(key)
        if key not in main_keys:
            findings.append(Finding(
                id="missing_citation_key",
                kind="mechanical",
                status="FAIL",
                severity="HIGH",
                message=f"\\cite{{{key}}} has no matching .bib, \\bibitem or .bbl entry.",
                evidence={"file": str(main_path), "line": line, "citation_key": key},
                fix_hint="Add the bibliography entry or correct the \\cite key.",
            ))

    if supplement_source and supplement_path is not None:
        for key, line in find_cites(supplement_source):
            used_keys.add(key)
            if key not in supplement_keys:
                findings.append(Finding(
                    id="missing_citation_key_supplement",
                    kind="mechanical",
                    status="FAIL",
                    severity="HIGH",
                    message=(f"Supplement \\cite{{{key}}} has no matching .bib, "
                             f"\\bibitem or .bbl entry."),
                    evidence={"file": str(supplement_path), "line": line, "citation_key": key},
                ))

    # \nocite: listed keys count as used; \nocite{*} uses every entry. An
    # undefined \nocite key drops silently from the reference list.
    nocite_all = False
    for source, path, keys in ((main_source, main_path, main_keys),
                               (supplement_source, supplement_path, supplement_keys)):
        if not source or path is None:
            continue
        for key, line in find_nocites(source):
            if key == "*":
                nocite_all = True
                continue
            used_keys.add(key)
            if key not in keys:
                findings.append(Finding(
                    id="missing_nocite_key",
                    kind="mechanical",
                    status="WARN",
                    severity="MEDIUM",
                    message=(f"\\nocite{{{key}}} has no matching .bib, \\bibitem or "
                             f".bbl entry; it will be missing from the references."),
                    evidence={"file": str(path), "line": line, "citation_key": key},
                    fix_hint="Add the bibliography entry or correct the \\nocite key.",
                ))

    # Bib bloat: entries defined but never cited.
    unused = set() if nocite_all else (main_keys | supplement_keys) - used_keys
    for key in sorted(unused):
        findings.append(Finding(
            id="unused_bib_entry",
            kind="mechanical",
            status="WARN",
            severity="LOW",
            message=f"Bibliography entry '{key}' is defined but never cited.",
            evidence={"citation_key": key},
            fix_hint="Remove the entry or add a citation.",
        ))

    return findings


def check_bib_entry_completeness(bib_entries: dict, bib_path: Path) -> list[Finding]:
    findings = []
    for key, entry in bib_entries.items():
        required = rules.BIBTEX_REQUIRED_FIELDS.get(entry["type"], [])
        missing = [r for r in required if r not in entry["fields"]]
        if missing:
            findings.append(Finding(
                id="incomplete_bib_entry",
                kind="mechanical",
                status="FAIL" if entry["type"] != "misc" else "WARN",
                severity="HIGH" if entry["type"] != "misc" else "LOW",
                message=(
                    f"BibTeX entry '{key}' (@{entry['type']}) is missing required "
                    f"fields: {', '.join(missing)}."
                ),
                evidence={"file": entry.get("file", str(bib_path)), "citation_key": key,
                          "type": entry["type"], "missing_fields": missing},
                fix_hint="Add the missing field(s) or change the entry type.",
            ))
    return findings


def check_citation_worklist(
    bib_entries: dict,
    cited_keys: set,
    duplicate_keys: dict,
) -> list[Finding]:
    """Mechanical bib-hygiene signals feeding the citation worklist.

    `duplicate_keys` maps each repeated key to the file of every definition,
    within one .bib or across several. Duplicate keys are a definite defect
    (mechanical WARN). Preprint / venue-
    upgrade flags and malformed-year flags are heuristic CANDIDATE: they point a
    human at an entry but never decide. The actual title/author/year/venue
    verification of every LOAD-BEARING citation is owned by
    stat-positioning-and-claims (web lookup), not this script.
    """
    findings = []

    for k, files in sorted(duplicate_keys.items()):
        findings.append(Finding(
            id="bib_duplicate_key", kind="mechanical", status="WARN", severity="HIGH",
            message=f"BibTeX key '{k}' is defined more than once; BibTeX keeps the first.",
            evidence={"file": files[0], "files": files, "citation_key": k},
            fix_hint="Remove or rename the duplicate @entry.",
        ))

    for key, entry in bib_entries.items():
        if key not in cited_keys:
            continue  # uncited entries are handled by the unused-entry check
        values = entry.get("values", {})
        haystack = " ".join(
            values.get(f, "") for f in
            ("archiveprefix", "journal", "journaltitle", "howpublished", "note", "series")
        ).lower()
        is_preprint = ("eprint" in entry.get("fields", set())) or any(
            re.search(p, haystack) for p in rules.ARXIV_MARKERS
        )
        if is_preprint:
            findings.append(Finding(
                id="bib_preprint_check_published", kind="heuristic",
                status="CANDIDATE", severity="REVIEW",
                message=(f"Cited entry '{key}' looks like a preprint; if a published "
                         f"version now exists, cite that (venue upgrade)."),
                evidence={"citation_key": key},
                review_question=("Has this work since appeared in a journal or "
                                 "proceedings? If so, cite the published version."),
            ))
        year = values.get("year", "").strip()
        if year and not rules.PLAUSIBLE_YEAR_RE.match(year):
            findings.append(Finding(
                id="bib_year_implausible", kind="heuristic",
                status="CANDIDATE", severity="REVIEW",
                message=f"Cited entry '{key}' has a non-standard year value '{year}'.",
                evidence={"citation_key": key, "year": year},
                review_question="Is this a typo, or a legitimate 'forthcoming'/'in press'?",
            ))
    return findings


# The cue scanner reads raw source. Comments, \verb spans and verbatim-like
# blocks are found in one left-to-right pass, so whichever starts first wins:
# a % inside \verb|...| is literal, and a \verb inside a comment is commented.
# Control words may be followed by spaces (\begin {tabular}, \input {file}).
_LITERAL_RE = re.compile(
    r"(?P<verb>\\verb\*?(?P<d>[^A-Za-z\s*])[^\n]*?(?P=d))"
    r"|(?P<block>\\begin\s*\{(?P<env>"
    + "|".join(re.escape(e) for e in rules.AI_TELL_VERBATIM_ENVS)
    + r")\}.*?(?:\\end\s*\{(?P=env)\}|\Z))"
    r"|(?P<comment>(?<!\\)%[^\n]*)", re.DOTALL)
_ENV_TOKEN_RE = re.compile(r"\\(begin|end)\s*\{([^}]+)\}")
_AI_TELL_INPUT_RE = re.compile(r"\\(?:input|include)\s*\{([^}]+)\}")
_AI_TELL_RES = {pid: re.compile(p) for pid, p in rules.AI_TELL_PATTERNS.items()}
_EM_DASH_RE = re.compile(rules.AI_TELL_EM_DASH)
_DEFENSIVE_RES = {pid: re.compile(p, re.IGNORECASE)
                  for pid, p in rules.DEFENSIVE_PATTERNS.items()}


def _ai_tell_text(source: str) -> str:
    """Blank comments, \\verb spans and verbatim-like blocks (in source order),
    then table blocks (nesting-aware), keeping newlines so line numbers hold.
    An unclosed block is blanked to the end of the file."""
    chars = list(source)

    def _blank(a: int, b: int) -> None:
        for i in range(a, b):
            if chars[i] != "\n":
                chars[i] = " "

    for m in _LITERAL_RE.finditer(source):
        _blank(m.start(), m.end())
    source = "".join(chars)
    depth, start = 0, 0
    for m in _ENV_TOKEN_RE.finditer(source):
        if m.group(2) not in rules.AI_TELL_TABLE_ENVS:
            continue
        if m.group(1) == "begin":
            if depth == 0:
                start = m.start()
            depth += 1
        elif depth:
            depth -= 1
            if depth == 0:
                _blank(start, m.end())
    if depth:
        _blank(start, len(source))
    return "".join(chars)


def ai_tell_files(path: Path, _chain: tuple = ()) -> list[tuple[Path, str]]:
    """Each file of a compilation unit as masked prose (comments, \\verb, verbatim
    and table blocks blanked), not inlined, so line numbers are the file's own.

    An \\input is followed only where it stands in prose, so a table body kept in
    its own file is skipped. Cycles stop on the recursion chain, so a fragment
    included twice is scanned twice.
    """
    # Advisory pass: any file-system error skips that file, never an audit error.
    try:
        resolved = path.resolve()
        if not path.is_file() or resolved in _chain:
            return []
        text = _ai_tell_text(path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return []
    out = [(path, text)]
    for m in _AI_TELL_INPUT_RE.finditer(text):
        try:
            cand = _input_path(path, m.group(1).strip())
        except OSError:
            continue
        if cand:
            out.extend(ai_tell_files(cand, _chain + (resolved,)))
    return out


def check_ai_tells(files: list[tuple[Path, str]]) -> list[Finding]:
    """Line-located AI-tell review cues; heuristic CANDIDATE, never the exit code.

    `files` is one compilation unit from `ai_tell_files`, so every hit carries its
    own file and line. The em-dash allowance is counted over the whole unit.
    """
    hits = []  # (file, line, pattern id, match)
    for path, text in files:
        for pid, rx in [("em_dash", _EM_DASH_RE)] + list(_AI_TELL_RES.items()):
            for m in rx.finditer(text):
                hits.append((path, text[:m.start()].count("\n") + 1, pid, m.group(0)))

    findings = []
    dashes = [h for h in hits if h[2] == "em_dash"]
    if len(dashes) > rules.AI_TELL_EM_DASH_ALLOWANCE:
        for path, line, _, _ in dashes:
            findings.append(Finding(
                id="ai_tell_em_dash", kind="heuristic", status="CANDIDATE", severity="REVIEW",
                message=(f"Em-dash in prose ({len(dashes)} in this document; at most "
                         f"{rules.AI_TELL_EM_DASH_ALLOWANCE} per paper)."),
                evidence={"file": str(path), "line": line},
                review_question="Can a comma, a period or a restructured sentence replace it?",
            ))
    for path, line, pid, match in hits:
        if pid == "em_dash":
            continue
        if pid.startswith("watchword"):
            question = ("Is the word doing technical work here? If it is decoration, "
                        "use the plain word (stat-style-discipline.md watchlist).")
        else:
            question = "Does the sentence need the connective? Cut it unless it carries logic."
        findings.append(Finding(
            id=f"ai_tell_{pid}", kind="heuristic", status="CANDIDATE", severity="REVIEW",
            message=f"AI-tell cue: '{match}'.",
            evidence={"file": str(path), "line": line, "match": match},
            review_question=question,
        ))
    return findings


def check_defensive_prose(files: list[tuple[Path, str]]) -> list[Finding]:
    """Line-located defensive-prose cues; heuristic CANDIDATE, never the exit code."""
    findings = []
    for path, text in files:
        for pid, rx in _DEFENSIVE_RES.items():
            for m in rx.finditer(text):
                match = " ".join(m.group(0).replace("~", " ").split())
                findings.append(Finding(
                    id=f"defensive_{pid}", kind="heuristic", status="CANDIDATE", severity="REVIEW",
                    message=f"Defensive-prose cue: '{match}'.",
                    evidence={"file": str(path), "line": text[:m.start()].count("\n") + 1,
                              "match": match},
                    review_question=(
                        "Does the sentence carry a hypothesis, scope, distinction, negative "
                        "result or needed disclosure? If so keep it; if not, delete it or state "
                        "what holds (stat-style-discipline.md, Defensive Prose)."),
                ))
    return findings


def check_image_files(
    main_source: str,
    supplement_source: str,
    main_path: Path,
    supplement_path: Optional[Path],
) -> list[Finding]:
    findings = []
    common_exts = ["", ".pdf", ".png", ".jpg", ".jpeg", ".eps"]

    def _check_one(path_str: str, src_file: Path, line: int) -> Optional[Finding]:
        # Resolve relative to the .tex file's directory.
        src_dir = src_file.parent
        for ext in common_exts:
            candidate = src_dir / (path_str + ext)
            if candidate.exists():
                return None
            # Also try the figures/ convention.
            candidate2 = src_dir / "figures" / (path_str + ext)
            if candidate2.exists():
                return None
        return Finding(
            id="missing_image_file",
            kind="mechanical",
            status="FAIL",
            severity="CRITICAL",
            message=f"\\includegraphics references '{path_str}' but the file is not found.",
            evidence={"file": str(src_file), "line": line, "image_path": path_str},
            fix_hint="Generate the figure or correct the path.",
        )

    for path_str, line in find_includegraphics(main_source):
        f = _check_one(path_str, main_path, line)
        if f:
            findings.append(f)
    if supplement_source and supplement_path is not None:
        for path_str, line in find_includegraphics(supplement_source):
            f = _check_one(path_str, supplement_path, line)
            if f:
                findings.append(f)
    return findings


def check_template_conformance(
    main_source: str, main_path: Path, venue: str
) -> list[Finding]:
    findings = []
    if venue == "none" or venue not in rules.VENUE_PROFILES:
        return findings
    profile = rules.VENUE_PROFILES[venue]

    # Documentclass
    docclass_re = profile["documentclass"]["pattern"]
    docclass_match = re.search(docclass_re, main_source)
    if not docclass_match:
        findings.append(Finding(
            id="venue_documentclass_missing",
            kind="mechanical",
            status="FAIL",
            severity="HIGH",
            message=f"{profile['name']} requires \\documentclass[...]{{article}} but the pattern was not found.",
            evidence={"file": str(main_path), "venue": venue},
            fix_hint=r"Use \documentclass[12pt]{article}.",
        ))
    else:
        options_str = docclass_match.group(1) if docclass_match.groups() else ""
        for req in profile["documentclass"]["required_options"]:
            if req not in options_str:
                findings.append(Finding(
                    id=f"venue_documentclass_missing_option_{req}",
                    kind="mechanical",
                    status="FAIL",
                    severity="HIGH",
                    message=f"{profile['name']} requires documentclass option '{req}'; found options '{options_str}'.",
                    evidence={"file": str(main_path), "venue": venue, "required": req,
                              "found_options": options_str},
                    fix_hint=fr"Add '{req}' to the \documentclass options, e.g. \documentclass[12pt]{{article}}.",
                ))

    # Required packages
    for pkg in profile["required_packages"]:
        if not re.search(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\b" + re.escape(pkg) + r"\b[^}]*\}", main_source):
            findings.append(Finding(
                id=f"venue_missing_package_{pkg}",
                kind="mechanical",
                status="WARN",
                severity="MEDIUM",
                message=f"{profile['name']} expects \\usepackage{{{pkg}}}; not found.",
                evidence={"file": str(main_path), "venue": venue, "package": pkg},
                fix_hint=fr"Add \usepackage{{{pkg}}} to the preamble.",
            ))

    # Spacing: required command must be present; forbidden commands must not be.
    spacing = profile["spacing"]
    if spacing.get("required_command"):
        cmd = spacing["required_command"]
        if cmd not in main_source:
            findings.append(Finding(
                id="venue_missing_required_spacing",
                kind="mechanical",
                status="FAIL",
                severity="HIGH",
                message=f"{profile['name']} requires {cmd}; not found in the source.",
                evidence={"file": str(main_path), "venue": venue, "required": cmd},
                fix_hint=fr"Add {cmd} (from \usepackage{{setspace}}) to the preamble.",
            ))
    for forbidden in spacing.get("forbidden_commands", []):
        if forbidden in main_source:
            findings.append(Finding(
                id=f"venue_forbidden_spacing_{forbidden.strip(chr(92))}",
                kind="mechanical",
                status="FAIL",
                severity="HIGH",
                message=f"{profile['name']} does not allow {forbidden}; the manuscript must be fully double-spaced.",
                evidence={"file": str(main_path), "venue": venue, "forbidden": forbidden},
                fix_hint=fr"Replace {forbidden} with \doublespacing.",
            ))

    # Geometry
    geom = profile["geometry"].get("required_pattern")
    if geom and not re.search(geom, main_source):
        findings.append(Finding(
            id="venue_geometry_margin_fail",
            kind="mechanical",
            status="FAIL",
            severity="MEDIUM",
            message=f"{profile['name']} requires geometry margin=1in; pattern not found.",
            evidence={"file": str(main_path), "venue": venue, "expected": geom},
            fix_hint=r"Add \usepackage[margin=1in]{geometry}.",
        ))

    # Citation policy
    if profile["citation"].get("forbid_plain_cite"):
        plain_cites = find_plain_cites(main_source)
        for raw, line in plain_cites:
            findings.append(Finding(
                id="venue_plain_cite_used",
                kind="mechanical",
                status="FAIL",
                severity="MEDIUM",
                message=f"{profile['name']} uses author-year citations; plain \\cite is not appropriate.",
                evidence={"file": str(main_path), "line": line, "match": raw},
                fix_hint=r"Use \citep{} or \citet{} from natbib.",
            ))

    return findings


def check_abstract_word_count(main_source: str, main_path: Path, venue: str) -> list[Finding]:
    abstract = extract_abstract(main_source)
    if abstract is None:
        return [Finding(
            id="abstract_not_found",
            kind="mechanical",
            status="WARN",
            severity="MEDIUM",
            message=r"No \begin{abstract}...\end{abstract} block found in the main source.",
            evidence={"file": str(main_path)},
            fix_hint="Add an abstract block or pass a sub-file that contains it via --main.",
        )]
    word_count = count_abstract_words(abstract)
    if venue == "none" or venue not in rules.VENUE_PROFILES:
        return [Finding(
            id="abstract_word_count",
            kind="mechanical",
            status="INFO",
            severity="LOW",
            message=f"Abstract word count: {word_count}.",
            evidence={"file": str(main_path), "word_count": word_count},
        )]
    profile = rules.VENUE_PROFILES[venue]
    rng = profile["abstract_words"]
    if word_count > rng["max"]:
        return [Finding(
            id="abstract_too_long",
            kind="mechanical",
            status="FAIL",
            severity="HIGH",
            message=(
                f"{profile['name']} expects abstract length {rng['min']}-{rng['max']} words; "
                f"counted {word_count}."
            ),
            evidence={"file": str(main_path), "venue": venue,
                      "word_count": word_count, "range": rng},
            fix_hint="Cut the second motivating paragraph or merge result-and-implication sentences.",
        )]
    if word_count < rng["min"]:
        return [Finding(
            id="abstract_too_short",
            kind="mechanical",
            status="WARN",
            severity="MEDIUM",
            message=(
                f"{profile['name']} expects abstract length {rng['min']}-{rng['max']} words; "
                f"counted {word_count}."
            ),
            evidence={"file": str(main_path), "venue": venue,
                      "word_count": word_count, "range": rng},
        )]
    return [Finding(
        id="abstract_word_count",
        kind="mechanical",
        status="PASS",
        severity="LOW",
        message=f"Abstract word count {word_count} is within {rng['min']}-{rng['max']}.",
        evidence={"file": str(main_path), "word_count": word_count, "range": rng},
    )]


def check_compile_log(log_path: Optional[Path]) -> list[Finding]:
    if log_path is None or not log_path.exists():
        return []
    text = log_path.read_text(encoding="utf-8", errors="replace")
    findings = []
    for pattern, severity, fid, fix_hint in rules.LOG_WARNING_PATTERNS:
        for m in re.finditer(pattern, text):
            status = "FAIL" if severity in ("HIGH", "CRITICAL") else "WARN"
            findings.append(Finding(
                id=fid,
                kind="mechanical",
                status=status,
                severity=severity,
                message=m.group(0).strip(),
                evidence={"file": str(log_path), "match": m.group(0).strip(),
                          "groups": list(m.groups())},
                fix_hint=fix_hint,
            ))
    return findings


# ---------------------------------------------------------------------------
# Output rendering
# ---------------------------------------------------------------------------

def render_json(findings: list[Finding], context: dict) -> str:
    return json.dumps(
        {
            "provenance": context,
            "summary": _summarize(findings),
            "findings": [asdict(f) for f in findings],
        },
        indent=2,
        sort_keys=False,
    )


def render_markdown(findings: list[Finding], context: dict) -> str:
    mech_fail = [f for f in findings if f.kind == "mechanical" and f.status == "FAIL"]
    mech_warn = [f for f in findings if f.kind == "mechanical" and f.status in ("WARN", "INFO")]
    mech_pass = [f for f in findings if f.kind == "mechanical" and f.status == "PASS"]
    heuristic = [f for f in findings if f.kind == "heuristic"]

    lines = ["# LaTeX Audit Report", ""]
    lines.append(f"- Script version: `{context['script_version']}`")
    lines.append(f"- Rules version: `{context['rules_version']}`")
    lines.append(f"- Rules digest: `{context['rules_digest']}`")
    lines.append(f"- Venue: `{context['venue']}`")
    lines.append(f"- Supplement mode: `{context['supplement_mode']}`")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    summary = _summarize(findings)
    lines.append(f"- Mechanical FAIL: {summary['mechanical']['FAIL']}")
    lines.append(f"- Mechanical WARN: {summary['mechanical']['WARN']}")
    lines.append(f"- Mechanical INFO: {summary['mechanical']['INFO']}")
    lines.append(f"- Mechanical PASS: {summary['mechanical']['PASS']}")
    lines.append(f"- Heuristic CANDIDATE: {summary['heuristic']['CANDIDATE']}")
    lines.append("")
    lines.append("**Exit code**: 0 only when mechanical FAIL = 0.")
    lines.append("")

    if mech_fail:
        lines.append("## Mechanical FAIL")
        lines.append("")
        for f in mech_fail:
            lines.extend(_render_finding(f))
            lines.append("")
    if mech_warn:
        lines.append("## Mechanical WARN / INFO")
        lines.append("")
        for f in mech_warn:
            lines.extend(_render_finding(f))
            lines.append("")
    if mech_pass:
        lines.append("## Mechanical PASS")
        lines.append("")
        for f in mech_pass:
            lines.extend(_render_finding(f))
            lines.append("")
    if heuristic:
        lines.append("## Review Cues (heuristic, never affects exit code)")
        lines.append("")
        for f in heuristic:
            lines.extend(_render_finding(f))
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _render_finding(f: Finding) -> list[str]:
    lines = [f"### `{f.id}` [{f.status} / {f.severity}]"]
    lines.append("")
    lines.append(f.message)
    if f.evidence:
        lines.append("")
        lines.append("Evidence:")
        for k, v in f.evidence.items():
            lines.append(f"- `{k}`: `{v}`")
    if f.fix_hint:
        lines.append("")
        lines.append(f"Fix: {f.fix_hint}")
    if f.review_question:
        lines.append("")
        lines.append(f"Review question: {f.review_question}")
    return lines


def _summarize(findings: list[Finding]) -> dict:
    summary = {
        "mechanical": {"PASS": 0, "FAIL": 0, "WARN": 0, "INFO": 0},
        "heuristic": {"CANDIDATE": 0, "REVIEW": 0},
    }
    for f in findings:
        if f.kind == "mechanical":
            summary["mechanical"][f.status] = summary["mechanical"].get(f.status, 0) + 1
        else:
            summary["heuristic"][f.status] = summary["heuristic"].get(f.status, 0) + 1
    return summary


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

def compute_rules_digest() -> str:
    """Hash the rules module source file. Catches data-only edits."""
    rules_path = HERE / "latex_audit_rules.py"
    if not rules_path.exists():
        return "unknown"
    return hashlib.sha256(rules_path.read_bytes()).hexdigest()[:16]


def discover_bibs(
    tex_path: Path, source: str, fallback: bool = True,
) -> tuple[list[Path], bool]:
    """Find every .bib named in any \\bibliography{a,b,...} of `source`.

    Returns (existing files, complete). BibTeX appends ".bib" to each name.
    `complete` means every named file exists; with `fallback` (the main file),
    refs.bib or references.bib stands in when no named file exists, and finding
    no .bib at all also counts as incomplete.
    """
    names = [n.strip() for m in re.finditer(r"\\bibliography\{([^}]+)\}", source)
             for n in m.group(1).split(",") if n.strip()]
    listed = [tex_path.parent / (n if n.endswith(".bib") else n + ".bib") for n in names]
    found = list(dict.fromkeys(p for p in listed if p.exists()))
    if not found and fallback:
        found = [p for p in (tex_path.parent / c for c in ("refs.bib", "references.bib"))
                 if p.exists()][:1]
    complete = all(p.exists() for p in listed) and (bool(found) or not fallback)
    return found, complete


def discover_bbl(tex_path: Path) -> Optional[Path]:
    """Return the compiled .bbl next to a .tex file (main.tex -> main.bbl), if any."""
    candidate = tex_path.with_suffix(".bbl")
    return candidate if candidate.exists() else None


def defined_bibitem_keys(
    source: str, tex_path: Optional[Path], use_bbl: bool,
) -> tuple[set[str], Optional[Path]]:
    """Keys from inline \\bibitem entries, plus the sibling .bbl when `use_bbl`."""
    keys = {k for k, _ in find_bibitems(source)}
    bbl_path = discover_bbl(tex_path) if (use_bbl and tex_path is not None) else None
    if bbl_path:
        keys |= {k for k, _ in find_bibitems(read_tex_source(bbl_path))}
    return keys, bbl_path


def run_audit(args: argparse.Namespace) -> tuple[list[Finding], dict]:
    main_path = Path(args.main).resolve()
    if not main_path.exists():
        raise FileNotFoundError(f"Main file not found: {main_path}")
    main_source = read_tex_source(main_path)

    supplement_path = Path(args.supplement).resolve() if args.supplement else None
    supplement_source = read_tex_source(supplement_path) if supplement_path else ""

    findings: list[Finding] = []

    # Template conformance
    findings.extend(check_template_conformance(main_source, main_path, args.venue))

    # Abstract word count
    findings.extend(check_abstract_word_count(main_source, main_path, args.venue))

    # ref / label
    findings.extend(check_ref_label_consistency(
        main_source, supplement_source, main_path, supplement_path, args.supplement_mode,
    ))

    # cite / bibliography. Keys come from every .bib named in \bibliography{},
    # from inline thebibliography \bibitem entries, and from the compiled .bbl
    # next to each file when its .bib set is incomplete (a stale .bbl must not
    # mask a key missing from a .bib that is present).
    main_bibs, main_complete = discover_bibs(main_path, main_source)
    supplement_bibs, supplement_complete = [], True
    if supplement_source:
        supplement_bibs, supplement_complete = discover_bibs(
            supplement_path, supplement_source, fallback=False)
    all_bibs = list(dict.fromkeys(main_bibs + supplement_bibs))
    bib_entries = parse_bibs(main_bibs)
    main_extra, main_bbl = defined_bibitem_keys(main_source, main_path, not main_complete)
    supplement_extra, supplement_bbl = set(), None
    if supplement_source:
        # The supplement's own \bibliography decides its .bbl use; else the main's.
        names_own = bool(supplement_bibs) or not supplement_complete
        supplement_extra, supplement_bbl = defined_bibitem_keys(
            supplement_source, supplement_path,
            not (supplement_complete if names_own else main_complete))
        supplement_extra |= set(parse_bibs(supplement_bibs))
        # A self-contained supplement compiles alone, so it needs its own entries.
        if args.supplement_mode != "separate-self-contained":
            supplement_extra |= main_extra
    findings.extend(check_cite_bib_consistency(
        main_source, supplement_source, bib_entries, main_path, supplement_path,
        frozenset(main_extra), frozenset(supplement_extra),
    ))
    if all_bibs:
        all_entries = parse_bibs(all_bibs)
        findings.extend(check_bib_entry_completeness(all_entries, all_bibs[0]))
        sources = [s for s in (main_source, supplement_source) if s]
        cited_keys = {k for s in sources for k, _ in find_cites(s) + find_nocites(s)}
        if "*" in cited_keys:
            cited_keys = set(all_entries)
        # Duplicates count within one compilation: the main's .bib set or the supplement's.
        duplicates: dict[str, list[str]] = {}
        for bibs in (main_bibs, supplement_bibs):
            for key, files in bib_key_files(bibs).items():
                if len(files) > 1:
                    duplicates.setdefault(key, files)
        findings.extend(check_citation_worklist(all_entries, cited_keys, duplicates))

    # Images
    findings.extend(check_image_files(main_source, supplement_source, main_path, supplement_path))

    # AI-tell and defensive-prose review cues (heuristic; never affect the exit code)
    for unit in (main_path, supplement_path):
        if unit:
            files = ai_tell_files(unit)
            findings.extend(check_ai_tells(files))
            findings.extend(check_defensive_prose(files))

    # Compile log
    if args.compile != "never":
        log_path = main_path.parent / "logs" / "main.compile.log"
        if not log_path.exists():
            log_path = main_path.with_suffix(".log")
        findings.extend(check_compile_log(log_path if log_path.exists() else None))

    # Provenance
    context = {
        "script_version": SCRIPT_VERSION,
        "rules_version": rules.RULES_VERSION,
        "rules_digest": compute_rules_digest(),
        "venue": args.venue,
        "supplement_mode": args.supplement_mode,
        "main": str(main_path),
        "supplement": str(supplement_path) if supplement_path else None,
        "bib": [str(p) for p in all_bibs],
        "bbl": [str(p) for p in (main_bbl, supplement_bbl) if p],
    }
    return findings, context


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(
        description="Mechanical LaTeX audit for statistics manuscripts.",
    )
    p.add_argument("--main", required=True, help="Path to main .tex file.")
    p.add_argument("--supplement", default=None, help="Optional path to supplement .tex.")
    p.add_argument(
        "--supplement-mode",
        choices=["separate-self-contained", "linked-appendix", "none"],
        default="none",
    )
    p.add_argument(
        "--venue",
        choices=["none", "jasa"],
        default="none",
        help="Venue profile for template conformance checks. v1: jasa only.",
    )
    p.add_argument(
        "--compile",
        choices=["auto", "never"],
        default="auto",
        help="auto: parse existing main.log if present. never: skip log parsing.",
    )
    p.add_argument("--json-out", default=None, help="Path to write structured JSON.")
    p.add_argument("--md-out", default=None, help="Path to write Markdown report.")

    args = p.parse_args(argv)

    try:
        findings, context = run_audit(args)
    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"ERROR: unexpected: {e}", file=sys.stderr)
        return 2

    json_payload = render_json(findings, context)
    md_payload = render_markdown(findings, context)

    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(json_payload, encoding="utf-8")
    if args.md_out:
        Path(args.md_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.md_out).write_text(md_payload, encoding="utf-8")
    if not args.json_out and not args.md_out:
        print(json_payload)

    return 1 if any(is_mechanical_fail(f) for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
