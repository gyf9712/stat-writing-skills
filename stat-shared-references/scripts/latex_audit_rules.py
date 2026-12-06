"""
latex_audit_rules.py — venue profiles and warning patterns for latex_audit.py.

Data only. No logic except small helpers tightly coupled to the data shape.
Edit this file to add a venue or to refine a regex catalog. Do not move the
rules into the audit script body; that is what `rules_digest` watches.

Rules versioning:
    Bump `RULES_VERSION` (semver) when behavior changes. The script also emits
    a `rules_digest` automatically; the two together pin provenance.
"""

import re

RULES_VERSION = "1.3.0"


# ---------------------------------------------------------------------------
# Citation worklist (item ③): preprint / venue-upgrade and year sanity
# ---------------------------------------------------------------------------
#
# Mechanical bib-hygiene signals. The actual title/author/year/venue
# verification is JUDGMENT owned by stat-positioning-and-claims (web lookup of
# every LOAD-BEARING citation, not a sample). These patterns only surface
# entries worth a human look; preprint flags are heuristic CANDIDATE and never
# affect the exit code.

# An entry whose journal/note/howpublished/series mentions one of these, or
# that carries an eprint field, is likely a preprint that may now have a
# published version (the "venue upgrade").
ARXIV_MARKERS = [
    r"arxiv",
    r"\bpreprint\b",
    r"in preparation",
    r"manuscript in prep",
    r"under review",
    r"submitted\b",
]

# A plausible 4-digit publication year. A present-but-malformed year is flagged
# (heuristic CANDIDATE, because "forthcoming"/"in press" are legitimate).
PLAUSIBLE_YEAR_RE = re.compile(r"^(18|19|20)\d{2}$")


# ---------------------------------------------------------------------------
# Log warning catalog
# ---------------------------------------------------------------------------
#
# Each entry: (regex_pattern, severity, finding_id, fix_hint).
# Severity is one of CRITICAL, HIGH, MEDIUM, LOW.
#
# These match lines in main.log produced by latex/latexmk. Matches are
# emitted as mechanical findings with status WARN (severity MEDIUM/LOW) or
# FAIL (severity HIGH/CRITICAL).

LOG_WARNING_PATTERNS = [
    (
        r"There were undefined references\.",
        "HIGH",
        "log_undefined_references",
        "Run pdflatex twice or fix the unresolved \\ref / \\eqref.",
    ),
    (
        r"Reference `([^']+)' on page (\d+) undefined",
        "HIGH",
        "log_undefined_reference_specific",
        "Add the missing \\label or correct the \\ref key.",
    ),
    (
        r"Citation `([^']+)' on page (\d+) undefined",
        "HIGH",
        "log_undefined_citation_specific",
        "Add the BibTeX entry or correct the \\cite key.",
    ),
    (
        r"There were multiply-defined labels\.",
        "HIGH",
        "log_multiply_defined_labels",
        "Rename or remove the duplicate \\label.",
    ),
    (
        r"Label `([^']+)' multiply defined",
        "HIGH",
        "log_multiply_defined_label_specific",
        "Rename one of the conflicting \\label uses.",
    ),
    (
        r"! LaTeX Error: File `([^']+)' not found",
        "CRITICAL",
        "log_file_not_found",
        "Generate or correctly path the missing file.",
    ),
    (
        r"Overfull \\hbox \(([0-9.]+)pt too wide\)",
        "MEDIUM",
        "log_overfull_hbox",
        "Break the long URL, formula, or word; or accept if <10pt and rare.",
    ),
    (
        r"Missing character: There is no",
        "MEDIUM",
        "log_missing_character",
        "Switch to a Unicode-aware font or escape the offending character.",
    ),
    (
        r"Package natbib Warning: Citation `([^']+)' undefined",
        "HIGH",
        "log_natbib_citation_undefined",
        "Add the BibTeX entry or correct the \\citep / \\citet key.",
    ),
]


# ---------------------------------------------------------------------------
# Venue profiles
# ---------------------------------------------------------------------------
#
# Each venue is a dict with the shape:
#   {
#     "name": str,
#     "documentclass": {
#       "pattern": regex matching the documentclass line,
#       "required_options": list of option substrings that must appear,
#       "forbidden_options": list of option substrings that must not appear,
#     },
#     "required_packages": list of package-name substrings,
#     "spacing": {
#       "required_command": str | None,  # e.g. \doublespacing
#       "forbidden_commands": list[str], # e.g. [\onehalfspacing]
#     },
#     "geometry": {
#       "required_pattern": regex | None,
#     },
#     "citation": {
#       "natbib_required": bool,
#       "forbid_plain_cite": bool,
#     },
#     "abstract_words": {"min": int, "max": int},
#     "bibliographystyle_pattern": regex | None,
#   }

VENUE_PROFILES = {
    "jasa": {
        "name": "JASA (Theory and Methods and Applications and Case Studies)",
        "documentclass": {
            "pattern": r"\\documentclass\[([^\]]*)\]\{article\}",
            "required_options": ["12pt"],
            "forbidden_options": [],
        },
        "required_packages": ["natbib", "setspace", "geometry", "amsmath"],
        "spacing": {
            "required_command": r"\doublespacing",
            "forbidden_commands": [r"\onehalfspacing", r"\singlespacing"],
        },
        "geometry": {
            "required_pattern": r"margin\s*=\s*1\s*in",
        },
        "citation": {
            "natbib_required": True,
            "forbid_plain_cite": True,
        },
        # ASA style guide (covers JASA and JCGS; checked 2026-12-03): "a limit of 200 words".
        # The minimum is a soft floor; recent JASA abstracts run about 175-220 words.
        "abstract_words": {"min": 150, "max": 200},
        "bibliographystyle_pattern": None,  # JASA-bundled .bst varies; treat as informational only
    },
}


# ---------------------------------------------------------------------------
# Required-field map for BibTeX entries
# ---------------------------------------------------------------------------
#
# Used by the bib-entry-completeness check. A field is required if it appears
# in the list for the entry type. Unknown entry types are not audited.

BIBTEX_REQUIRED_FIELDS = {
    "article": ["author", "title", "journal", "year"],
    "inproceedings": ["author", "title", "booktitle", "year"],
    "book": ["author", "title", "publisher", "year"],
    "incollection": ["author", "title", "booktitle", "publisher", "year"],
    "techreport": ["author", "title", "institution", "year"],
    "phdthesis": ["author", "title", "school", "year"],
    "mastersthesis": ["author", "title", "school", "year"],
    "misc": [],  # Misc has no required fields; mark only missing year as INFO
    "unpublished": ["author", "title", "note"],
}


# ---------------------------------------------------------------------------
# AI-tell review cues (CANDIDATE only — never affects exit code)
# ---------------------------------------------------------------------------
#
# Line-located cues for stat-style-discipline.md. prose_metrics.py measures the
# rates against the published bands; these patterns say where each hit is.
# Searched outside comments and outside tabular / verbatim blocks, where a dash
# marks an empty cell. "In this section, we ..." and "Here, we ..." openers are
# not listed: an opener that states the content is allowed, and no regex can
# tell it from one that only announces (prose_metrics.py counts openers).

# Em-dash: LaTeX `---` or the Unicode character. At most one per paper, so hits
# are reported only past the allowance, counted over the whole compilation unit;
# past it, every hit is listed so the author chooses which one to keep.
AI_TELL_EM_DASH = r"(?<!-)---(?!-)|\u2014"
AI_TELL_EM_DASH_ALLOWANCE = 1

# Blocks whose content is not body prose. Verbatim-like blocks end at their first
# \end and are blanked first, so nothing inside them opens a block or an \input;
# table blocks may nest.
AI_TELL_VERBATIM_ENVS = ("verbatim", "verbatim*", "Verbatim", "Verbatim*", "lstlisting",
                         "minted", "comment")
AI_TELL_TABLE_ENVS = ("tabular", "tabular*", "tabularx", "tabulary", "longtable", "array")

AI_TELL_PATTERNS = {
    "empty_connective_importantly": r"\bImportantly,",
    "empty_connective_notably": r"\bNotably,",
    "empty_connective_worth_noting": r"\bIt is worth noting that\b",
    "watchword_delve": r"\bdelve\b",
    "watchword_pivotal": r"\bpivotal\b",
    "watchword_landscape": r"\blandscape\b",
    "watchword_underscore": r"\bunderscore\b",
    "watchword_noteworthy": r"\bnoteworthy\b",
    "watchword_leveraging": r"\bleveraging\b",
}


# ---------------------------------------------------------------------------
# Defensive-prose review cues (CANDIDATE only — never affects exit code)
# ---------------------------------------------------------------------------
#
# Line-located cues for stat-style-discipline.md, "Defensive Prose". Only fixed
# wordings are listed; whether a hit is substantive (scope, distinction,
# negative result) is the author's judgment. Plain "not", "only" and "may" are
# deliberately absent: they carry mathematics far more often than defense.
# Matched case-insensitively, across source line breaks and ties, over the same
# masked prose as the AI-tell cues.
_GAP = r"(?:\s|~)+"


def _words(*alternatives: str) -> str:
    return r"\b(?:" + "|".join(a.replace(" ", _GAP) for a in alternatives) + r")\b"


DEFENSIVE_PATTERNS = {
    "disclaimed_claim": _words(
        r"we (?:do not|don't) (?:claim|argue|suggest|assert|contend|mean)",
        r"we are not (?:claiming|arguing|suggesting|asserting)",
        r"we make no claim",
    ),
    "negation_first": _words(r"not (?:merely|simply|just)"),
    "reading_guard": _words(
        r"should not be (?:interpreted|read|construed|taken|viewed|regarded|mistaken)",
        r"(?:is|are) not (?:intended|meant) (?:to|as)",
    ),
    "emphatic_aside": _words(
        r"we (?:emphasi[sz]e|stress|caution|hasten to add) that",
        r"to be clear",
    ),
    "draft_history": _words(
        r"(?:earlier|previous|prior) (?:version|draft)s? of (?:this|the|our) "
        r"(?:paper|manuscript|article|work|appendix|supplement)",
        r"in (?:an|our) (?:earlier|previous|prior) (?:version|draft)",
    ),
}
