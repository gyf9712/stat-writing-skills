"""
Rule data for review_regression.py. Data only (plus the small normalizer).

Bump RULES_VERSION when the ID patterns change.
"""

import re

RULES_VERSION = "1.1.0"

# Canonical concern-ID patterns. These IDs are owned by project artifacts
# (CLAIM_SUPPORT_MAP -> CS#, PRIOR_WORK_MATRIX -> PW#, TECHNICAL_RISK_REGISTER
# -> TR#, assumption lock -> A#, issue register -> I-##) or by the manuscript's
# theorem-environment labels. They are NOT the review's own section numbering,
# which the model can silently renumber across cycles — keying on canonical IDs
# is what makes the regression check sound.
#
# Each pattern requires a digit or a label separator, so prose words cannot
# match by accident. Every pattern is also guarded against hyphen compounds
# ("non-def-initive" is not a def- label): the match may not be preceded by a
# word character or a hyphen.
_NB = r"(?<![\w-])"

# (prefix) IDs: optional hyphen, normalized to PREFIX<digits> (CS-04 == CS04).
PREFIXED_ID_PATTERN = _NB + r"(CS|PW|TR)-?(\d+)\b"
# Assumption ids A3 (and "(A3)"); issue ids I-01.
ASSUMPTION_ID_PATTERN = _NB + r"A(\d+)\b"
ISSUE_ID_PATTERN = _NB + r"I-(\d+)\b"
# LaTeX-style labels.
LABEL_ID_PATTERN = _NB + r"(?:thm|lem|prop|cor|defn|def|ass|assumption|asm|eq|sec|fig|tab)[:\-][\w:\-]+"
# Prose references: "Theorem 2.1", "Thm.~3", "Assumption 3", "Lemma 4a".
PROSE_REF_PATTERN = (
    _NB + r"(Theorem|Thm|Lemma|Lem|Proposition|Prop|Corollary|Cor|Assumption|Assump|Definition|Defn)"
    r"s?\.?[\s~]+(\d+(?:\.\d+)*[a-z]?)(?![\w.]*\w)"
)
PROSE_CANONICAL = {
    "theorem": "Theorem", "thm": "Theorem",
    "lemma": "Lemma", "lem": "Lemma",
    "proposition": "Proposition", "prop": "Proposition",
    "corollary": "Corollary", "cor": "Corollary",
    "assumption": "Assumption", "assump": "Assumption",
    "definition": "Definition", "defn": "Definition",
}

CANONICAL_ID_PATTERNS = [PREFIXED_ID_PATTERN, ASSUMPTION_ID_PATTERN, ISSUE_ID_PATTERN,
                         LABEL_ID_PATTERN, PROSE_REF_PATTERN]

_PREFIXED = re.compile(PREFIXED_ID_PATTERN)
_ASSUMPTION = re.compile(ASSUMPTION_ID_PATTERN)
_ISSUE = re.compile(ISSUE_ID_PATTERN)
_LABEL = re.compile(LABEL_ID_PATTERN)
_PROSE = re.compile(PROSE_REF_PATTERN, re.I)


def extract_ids(text: str) -> set:
    """Return the set of canonical IDs appearing in text.

    Normalization:
      - CS-04 and CS04 give the same ID 'CS04' (likewise PW, TR); I-01 stays 'I-01'.
      - 'Assumption 3' and 'A3' give 'A3'; other prose references normalize to
        'Theorem 2.1', 'Lemma 4', ... regardless of Thm./Theorem~ spelling.
      - Trailing separators are stripped so that a disposition line like
        'thm:main: resolved' yields the same ID as a reference '\\ref{thm:main}'.
    """
    ids = set()
    for m in _PREFIXED.finditer(text):
        ids.add(f"{m.group(1)}{m.group(2)}")
    for m in _ASSUMPTION.finditer(text):
        ids.add(f"A{m.group(1)}")
    for m in _ISSUE.finditer(text):
        ids.add(f"I-{m.group(1)}")
    for m in _LABEL.finditer(text):
        ids.add(m.group(0).rstrip(":-"))
    for m in _PROSE.finditer(text):
        kind = PROSE_CANONICAL[m.group(1).lower()]
        num = m.group(2)
        if kind == "Assumption" and re.fullmatch(r"\d+", num):
            ids.add(f"A{num}")
        else:
            ids.add(f"{kind} {num}")
    return ids
