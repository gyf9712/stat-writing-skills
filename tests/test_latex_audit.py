"""
Stdlib unittest for latex_audit.py. No external dependencies.

Run from repo root:
    python -m unittest tests.test_latex_audit

Verifies that the audit catches every check the fixture is designed to
exercise:

- JASA 12pt missing
- JASA \onehalfspacing forbidden
- JASA \doublespacing missing
- JASA geometry margin missing
- Abstract over 200 words
- Undefined \ref
- Missing citation key
- Unused bib entry
- Incomplete bib entry
- Existing image passes
- Missing image fails
- Cross-file ref main -> supplement
- Cross-file ref supplement -> main
- Compile log: undefined ref, undefined citation, overfull hbox, file not found
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "stat-shared-references" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import latex_audit  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "latex_audit"


class LatexAuditFixtureTest(unittest.TestCase):
    """Run audit on the fixture and check expected finding ids appear."""

    @classmethod
    def setUpClass(cls):
        argv = [
            "--main", str(FIXTURE / "main.tex"),
            "--supplement", str(FIXTURE / "supplement.tex"),
            "--supplement-mode", "separate-self-contained",
            "--venue", "jasa",
            "--compile", "auto",
        ]
        args = latex_audit.main.__wrapped__ if hasattr(latex_audit.main, "__wrapped__") else None
        # Easier: call run_audit directly.
        parser = _build_parser()
        ns = parser.parse_args(argv)
        cls.findings, cls.context = latex_audit.run_audit(ns)
        cls.ids = [f.id for f in cls.findings]

    def _assert_id(self, target_substring: str):
        matches = [fid for fid in self.ids if target_substring in fid]
        self.assertTrue(
            matches,
            f"expected a finding id containing {target_substring!r}; "
            f"got: {self.ids}",
        )

    def _assert_no_id(self, target_substring: str):
        matches = [fid for fid in self.ids if target_substring in fid]
        self.assertFalse(matches, f"did not expect {target_substring!r}; got {matches}")

    # Template conformance
    def test_jasa_12pt_missing(self):
        self._assert_id("venue_documentclass_missing_option_12pt")

    def test_jasa_onehalfspacing_forbidden(self):
        self._assert_id("venue_forbidden_spacing_onehalfspacing")

    def test_jasa_doublespacing_required(self):
        self._assert_id("venue_missing_required_spacing")

    def test_jasa_geometry_margin(self):
        self._assert_id("venue_geometry_margin_fail")

    def test_plain_cite_flagged(self):
        self._assert_id("venue_plain_cite_used")

    # Abstract
    def test_abstract_too_long(self):
        self._assert_id("abstract_too_long")

    # ref / label
    def test_undefined_ref(self):
        self._assert_id("undefined_ref")

    def test_cross_file_main_to_supplement(self):
        self._assert_id("cross_file_ref_main_to_supplement")

    def test_cross_file_supplement_to_main(self):
        self._assert_id("cross_file_ref_supplement_to_main")

    # cite / bib
    def test_missing_citation_key(self):
        self._assert_id("missing_citation_key")

    def test_unused_bib_entry(self):
        self._assert_id("unused_bib_entry")

    def test_incomplete_bib_entry(self):
        self._assert_id("incomplete_bib_entry")

    # citation worklist (item ③)
    def test_bib_duplicate_key(self):
        self._assert_id("bib_duplicate_key")
        dupes = [f.evidence.get("citation_key") for f in self.findings if f.id == "bib_duplicate_key"]
        self.assertIn("jones2021", dupes)

    def test_preprint_flagged(self):
        self._assert_id("bib_preprint_check_published")
        keys = [f.evidence.get("citation_key") for f in self.findings
                if f.id == "bib_preprint_check_published"]
        self.assertIn("arxiv_preprint2023", keys)

    def test_year_implausible_flagged(self):
        self._assert_id("bib_year_implausible")
        keys = [f.evidence.get("citation_key") for f in self.findings
                if f.id == "bib_year_implausible"]
        self.assertIn("badyear2022", keys)

    def test_worklist_findings_are_advisory(self):
        # Preprint + year flags are heuristic CANDIDATE; they never affect exit code.
        for f in self.findings:
            if f.id in ("bib_preprint_check_published", "bib_year_implausible"):
                self.assertEqual(f.kind, "heuristic")
                self.assertEqual(f.status, "CANDIDATE")
                self.assertFalse(latex_audit.is_mechanical_fail(f))

    def test_published_entry_not_preprint_flagged(self):
        keys = [f.evidence.get("citation_key") for f in self.findings
                if f.id == "bib_preprint_check_published"]
        self.assertNotIn("jones2021", keys)

    # images
    def test_missing_image(self):
        self._assert_id("missing_image_file")

    def test_present_image_silent_pass(self):
        # Present images should not generate a missing_image_file finding.
        # We do not test for a positive PASS finding because we do not emit one.
        present_findings = [
            f for f in self.findings
            if f.id == "missing_image_file" and "present" in str(f.evidence.get("image_path", ""))
        ]
        self.assertEqual(present_findings, [], "figures/present should not be flagged missing")

    # compile log
    def test_log_undefined_ref(self):
        self._assert_id("log_undefined_reference_specific")

    def test_log_undefined_citation(self):
        self._assert_id("log_undefined_citation_specific")

    def test_log_overfull_hbox(self):
        self._assert_id("log_overfull_hbox")

    def test_log_file_not_found(self):
        self._assert_id("log_file_not_found")

    # Provenance fields populated
    def test_provenance_populated(self):
        for key in ["script_version", "rules_version", "rules_digest", "venue", "supplement_mode"]:
            self.assertIn(key, self.context)
            self.assertTrue(self.context[key])


class ExitCodeTest(unittest.TestCase):
    """The fixture should produce exit code 1 (at least one mechanical FAIL)."""

    def test_exit_code_is_one(self):
        argv = [
            "--main", str(FIXTURE / "main.tex"),
            "--supplement", str(FIXTURE / "supplement.tex"),
            "--supplement-mode", "separate-self-contained",
            "--venue", "jasa",
            "--compile", "auto",
        ]
        code = latex_audit.main(argv)
        self.assertEqual(code, 1)


_JASA_PREAMBLE = (
    "\\documentclass[12pt]{article}\n"
    "\\usepackage{amsmath}\n"
    "\\usepackage{natbib}\n"
    "\\usepackage{setspace}\n"
    "\\usepackage[margin=1in]{geometry}\n"
    "\\doublespacing\n"
    "\\begin{document}\n"
    "\\begin{abstract}\n" + " ".join(["word"] * 180) + "\n\\end{abstract}\n"
)

# natbib .bbl label shapes: braced, line-wrapped, nested \natexlab, and no label.
_THEBIBLIOGRAPHY = r"""
\begin{thebibliography}{4}
\bibitem[{Fan and Li(2001)}]{fan2001}
Fan, J. and Li, R. (2001). Variable selection. \emph{JASA}.
\bibitem[Bai and
  Perron(1998)]{bai1998}
Bai, J. and Perron, P. (1998). Multiple structural changes. \emph{Econometrica}.
\bibitem[{Smith et~al.(2020{\natexlab{a}})}]{smith2020a}
Smith, A. et al. (2020a). A paper.
\bibitem{plainkey}
Doe, J. (2019). Another paper.
\end{thebibliography}
"""

_CITES = r"\citet{fan2001} and \citep[see][]{bai1998, smith2020a}; also \citep{plainkey}." "\n"


class _TempPaperTest(unittest.TestCase):
    """Base: write a small JASA-conformant paper into a temp dir and audit it."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, name: str, text: str) -> Path:
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def _audit(self, supplement: bool = False, mode: str = "none"):
        out = self.dir / "audit.json"
        argv = ["--main", str(self.dir / "main.tex"), "--venue", "jasa",
                "--compile", "never", "--supplement-mode", mode, "--json-out", str(out)]
        if supplement:
            argv += ["--supplement", str(self.dir / "supplement.tex")]
        code = latex_audit.main(argv)
        payload = json.loads(out.read_text(encoding="utf-8"))
        missing = [(f["id"], f["evidence"].get("citation_key")) for f in payload["findings"]
                   if f["id"].startswith("missing_citation_key")]
        return code, missing, payload


class JasaAbstractCapTest(_TempPaperTest):
    """ASA style guide: a limit of 200 words; 200 passes, 201 fails."""

    def _abstract_ids(self, n_words: int) -> list:
        pre = _JASA_PREAMBLE.replace(" ".join(["word"] * 180), " ".join(["word"] * n_words))
        self._write("main.tex", pre + "\\end{document}\n")
        _, _, payload = self._audit()
        return [f["id"] for f in payload["findings"] if f["id"].startswith("abstract")]

    def test_200_words_passes(self):
        self.assertNotIn("abstract_too_long", self._abstract_ids(200))

    def test_201_words_fails(self):
        self.assertIn("abstract_too_long", self._abstract_ids(201))


class DefensiveProseCueTest(_TempPaperTest):
    """Defensive-prose cues are heuristic CANDIDATEs located by line (script 1.5.0)."""

    def _cues(self, body: str):
        self._write("main.tex", _JASA_PREAMBLE + body + "\\end{document}\n")
        code, _, payload = self._audit()
        return code, [f for f in payload["findings"] if f["id"].startswith("defensive_")]

    def test_each_pattern_fires_and_never_affects_exit_code(self):
        code, cues = self._cues(
            "We do not claim that the rate is optimal.\n"
            "The test does not merely reject.\n"
            "This bound should not be interpreted as sharp.\n"
            "We emphasize that (A1) is mild.\n"
            "An earlier version of this manuscript used a pilot.\n"
        )
        self.assertEqual(code, 0)
        self.assertEqual(
            {f["id"] for f in cues},
            {"defensive_disclaimed_claim", "defensive_negation_first",
             "defensive_reading_guard", "defensive_emphatic_aside", "defensive_draft_history"},
        )
        self.assertTrue(all(f["kind"] == "heuristic" and f["status"] == "CANDIDATE" for f in cues))

    def test_wrapped_and_tied_phrase_located_on_its_first_line(self):
        _, cues = self._cues("Filler.\nHere WE DO NOT\n  claim~a rate.\n")
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0]["evidence"]["match"].lower(), "we do not claim")
        lines = (self.dir / "main.tex").read_text(encoding="utf-8").splitlines()
        self.assertIn("WE DO NOT", lines[cues[0]["evidence"]["line"] - 1])

    def test_mathematical_negation_and_comments_are_silent(self):
        _, cues = self._cues(
            "The limit does not exist and the law has no atoms.\n"
            "Only (A1) is needed, and the bound may fail without it.\n"
            "% we do not claim anything here\n"
            "An earlier version of the theorem is due to others.\n"
        )
        self.assertEqual(cues, [])


class AiTellCueTest(_TempPaperTest):
    """AI-tell cues are heuristic CANDIDATEs located by line (script 1.4.0)."""

    _BODY = (
        "In this section, we show that the bootstrap is consistent.\n"   # allowed opener
        "Here, we prove the bound under (A1).\n"                         # allowed opener
        "Importantly, the estimator is unbiased.\n"
        "We delve into the proof --- which is short --- below.\n"
        "% delve --- a commented cue\n"
        "A 50\\% rise, \\verb|---| and \\verb+Notably,+ in code.\n"
        "\\begin{tabular}{lc}\nOracle & --- \\\\\n"
        "\\begin{tabular}{c}a\\\\ b\\end{tabular} & --- \\\\\n\\end{tabular}\n"
        "\\begin{verbatim*}\nNotably, ---\n\\end{verbatim*}\n"
    )

    def _cues(self, body: str):
        self._write("main.tex", _JASA_PREAMBLE + body + "\\end{document}\n")
        code, _, payload = self._audit()
        return code, [f for f in payload["findings"] if f["id"].startswith("ai_tell")]

    def test_cues_located_and_never_affect_exit_code(self):
        code, cues = self._cues(self._BODY)
        self.assertEqual(code, 0)
        self.assertTrue(cues)
        self.assertTrue(all(f["kind"] == "heuristic" and f["status"] == "CANDIDATE" for f in cues))
        ids = {f["id"] for f in cues}
        self.assertIn("ai_tell_empty_connective_importantly", ids)
        self.assertIn("ai_tell_watchword_delve", ids)
        self.assertFalse(any("section" in i or "here_we" in i for i in ids))
        delve = next(f for f in cues if f["id"] == "ai_tell_watchword_delve")
        text = (self.dir / "main.tex").read_text(encoding="utf-8").splitlines()
        self.assertIn("delve", text[delve["evidence"]["line"] - 1])

    def test_comments_tables_verbatim_and_verb_are_skipped(self):
        # Only the prose line 'We delve ... --- ... --- ...' carries cues besides 'Importantly,'.
        _, cues = self._cues(self._BODY)
        self.assertEqual(sum(f["id"] == "ai_tell_em_dash" for f in cues), 2)
        self.assertEqual(sum(f["id"] == "ai_tell_watchword_delve" for f in cues), 1)
        self.assertFalse(any(f["id"] == "ai_tell_empty_connective_notably" for f in cues))

    def test_escaped_percent_is_not_a_comment(self):
        _, cues = self._cues("A 50\\% rise; Importantly, it holds.\n")
        self.assertTrue(any(f["id"] == "ai_tell_empty_connective_importantly" for f in cues))

    def test_one_em_dash_is_allowed_and_mixed_spellings_count(self):
        _, cues = self._cues("A single dash --- here.\n\\begin{tabular}{c}---\\end{tabular}\n")
        self.assertFalse(any(f["id"] == "ai_tell_em_dash" for f in cues))
        _, cues = self._cues("One --- and one \u2014 here.\n")
        self.assertEqual(sum(f["id"] == "ai_tell_em_dash" for f in cues), 2)

    def test_input_files_keep_their_own_file_and_line(self):
        self._write("sec.tex", "Plain text.\nWe delve here.\n")
        _, cues = self._cues("\\input{sec}\nNotably, the root line.\n")
        by_id = {f["id"]: f["evidence"] for f in cues}
        self.assertEqual(Path(by_id["ai_tell_watchword_delve"]["file"]).name, "sec.tex")
        self.assertEqual(by_id["ai_tell_watchword_delve"]["line"], 2)
        root = by_id["ai_tell_empty_connective_notably"]
        self.assertEqual(Path(root["file"]).name, "main.tex")
        lines = (self.dir / "main.tex").read_text(encoding="utf-8").splitlines()
        self.assertIn("Notably,", lines[root["line"] - 1])

    def test_table_bodies_and_verb_inputs_are_not_followed(self):
        self._write("rows.tex", "a & --- \\\\\nb & --- \\\\\nNotably, x & y \\\\\n")
        self._write("sec.tex", "We delve here.\n")
        _, cues = self._cues("\\begin{tabular}{cc}\n\\input{rows}\n\\end{tabular}\n"
                             "Code \\verb|\\input{sec}| only.\n")
        self.assertEqual(cues, [])

    def test_verbatim_with_literal_begin_does_not_hide_later_prose(self):
        _, cues = self._cues("\\begin{verbatim}\n\\begin{tabular}{c}\n\\end{verbatim}\n"
                             "\\verb|\\begin{tabular}|\nNotably, later prose.\n")
        self.assertTrue(any(f["id"] == "ai_tell_empty_connective_notably" for f in cues))

    def test_percent_inside_verb_is_literal(self):
        _, cues = self._cues("Code \\verb|50%| Notably, real prose.\n")
        self.assertTrue(any(f["id"] == "ai_tell_empty_connective_notably" for f in cues))

    def test_spaced_control_words(self):
        self._write("child.tex", "We delve here.\n")
        _, cues = self._cues("\\begin {tabular}{c}\nNotably, a cell \\\\\n\\end {tabular}\n"
                             "\\input {child}\n")
        ids = [f["id"] for f in cues]
        self.assertNotIn("ai_tell_empty_connective_notably", ids)
        self.assertIn("ai_tell_watchword_delve", ids)

    def test_input_naming_a_directory_does_not_change_exit_code(self):
        (self.dir / "tests").mkdir()
        code, cues = self._cues("\\newcommand{\\unusedexample}{\\input {tests}}\nNotably, text.\n")
        self.assertEqual(code, 0)
        self.assertTrue(any(f["id"] == "ai_tell_empty_connective_notably" for f in cues))

    def test_permission_error_in_input_lookup_does_not_change_exit_code(self):
        original = latex_audit._input_path

        def _lookup(path, sub_name):
            if sub_name == "locked":
                raise PermissionError(13, "Permission denied", sub_name)
            return original(path, sub_name)

        with mock.patch.object(latex_audit, "_input_path", side_effect=_lookup):
            code, cues = self._cues("\\input {locked}\nNotably, text.\n")
        self.assertEqual(code, 0)
        self.assertTrue(any(f["id"] == "ai_tell_empty_connective_notably" for f in cues))

    def test_fragment_included_twice_is_counted_twice(self):
        self._write("sec.tex", "One --- here.\n")
        _, cues = self._cues("\\input{sec}\n\\input{sec}\n")
        self.assertEqual(sum(f["id"] == "ai_tell_em_dash" for f in cues), 2)

    def test_em_dash_allowance_spans_the_unit(self):
        self._write("sec.tex", "One --- here.\n")
        _, cues = self._cues("\\input{sec}\nAnother --- there.\n")
        self.assertEqual(sum(f["id"] == "ai_tell_em_dash" for f in cues), 2)


class ThebibliographyTest(_TempPaperTest):
    """Keys defined by \\bibitem or a compiled .bbl count as defined (script 1.1.0)."""

    def test_find_bibitems_label_shapes(self):
        keys = [k for k, _ in latex_audit.find_bibitems(_THEBIBLIOGRAPHY)]
        self.assertEqual(keys, ["fan2001", "bai1998", "smith2020a", "plainkey"])

    def test_all_keys_present_passes(self):
        self._write("main.tex", _JASA_PREAMBLE + _CITES + _THEBIBLIOGRAPHY + "\\end{document}\n")
        code, missing, payload = self._audit()
        self.assertEqual(missing, [])
        self.assertEqual(code, 0, [f for f in payload["findings"] if f["status"] == "FAIL"])

    def test_missing_key_still_fails(self):
        self._write("main.tex", _JASA_PREAMBLE + _CITES + r"\citet{absent2019}" + "\n"
                    + _THEBIBLIOGRAPHY + "\\end{document}\n")
        code, missing, _ = self._audit()
        self.assertEqual(missing, [("missing_citation_key", "absent2019")])
        self.assertEqual(code, 1)

    def test_bbl_next_to_main_counts_when_no_bib(self):
        self._write("main.tex", _JASA_PREAMBLE + _CITES
                    + "\\bibliographystyle{plainnat}\n\\bibliography{refs}\n\\end{document}\n")
        self._write("main.bbl", _THEBIBLIOGRAPHY)
        code, missing, payload = self._audit()
        self.assertEqual(missing, [])
        self.assertEqual(code, 0)
        self.assertEqual(payload["provenance"]["bbl"], [str(self.dir.resolve() / "main.bbl")])

    def test_stale_bbl_does_not_mask_missing_bib_entry(self):
        self._write("main.tex", _JASA_PREAMBLE + r"\citet{fan2001}" + "\n"
                    + "\\bibliography{refs}\n\\end{document}\n")
        self._write("refs.bib", "@misc{other2000,\n  title = {Other},\n  year = {2000}\n}\n")
        self._write("main.bbl", _THEBIBLIOGRAPHY)
        code, missing, _ = self._audit()
        self.assertEqual(missing, [("missing_citation_key", "fan2001")])
        self.assertEqual(code, 1)

    def test_self_contained_supplement_needs_own_entries(self):
        self._write("main.tex", _JASA_PREAMBLE + _CITES + _THEBIBLIOGRAPHY + "\\end{document}\n")
        self._write("supplement.tex", "\\begin{document}\n\\citet{fan2001}\n\\end{document}\n")
        _, missing, _ = self._audit(supplement=True, mode="separate-self-contained")
        self.assertEqual(missing, [("missing_citation_key_supplement", "fan2001")])
        _, missing, _ = self._audit(supplement=True, mode="linked-appendix")
        self.assertEqual(missing, [])
        self._write("supplement.tex", "\\begin{document}\n\\citet{fan2001}\n"
                    + _THEBIBLIOGRAPHY + "\\end{document}\n")
        _, missing, _ = self._audit(supplement=True, mode="separate-self-contained")
        self.assertEqual(missing, [])


def _bib(*keys: str) -> str:
    return "".join(f"@article{{{k},\n  author = {{A}},\n  title = {{T}},\n"
                   f"  journal = {{J}},\n  year = {{2001}}\n}}\n" for k in keys)


def _ids(payload: dict, prefix: str) -> list:
    return sorted(f["evidence"].get("citation_key") for f in payload["findings"]
                  if f["id"] == prefix)


class BibliographyFilesTest(_TempPaperTest):
    """Every file in \\bibliography{a,b} is read, and \\nocite counts as use (script 1.2.0)."""

    def _main(self, body: str, bibs: str = "a,more.refs") -> None:
        self._write("main.tex", _JASA_PREAMBLE + body + "\n\\bibliographystyle{plainnat}\n"
                    f"\\bibliography{{{bibs}}}\n\\end{{document}}\n")

    def test_every_listed_bib_is_read(self):
        self._main(r"\citet{inA} and \citet{inB}.")
        self._write("a.bib", _bib("inA"))
        self._write("more.refs.bib", _bib("inB"))  # BibTeX appends .bib to the name
        code, missing, payload = self._audit()
        self.assertEqual(missing, [])
        self.assertEqual(code, 0, [f for f in payload["findings"] if f["status"] == "FAIL"])
        self.assertEqual(len(payload["provenance"]["bib"]), 2)

    def test_missing_listed_bib_fails_unless_bbl_stands_in(self):
        self._main(r"\citet{inA} and \citet{inB}.")
        self._write("a.bib", _bib("inA"))
        code, missing, _ = self._audit()
        self.assertEqual(missing, [("missing_citation_key", "inB")])
        self.assertEqual(code, 1)
        self._write("main.bbl", "\\begin{thebibliography}{2}\n\\bibitem[A(2001)]{inA}\n"
                    "\\bibitem[B(2001)]{inB}\n\\end{thebibliography}\n")
        code, missing, _ = self._audit()
        self.assertEqual((code, missing), (0, []))

    def test_duplicate_key_across_files(self):
        self._main(r"\citet{inA}.")
        self._write("a.bib", _bib("inA"))
        self._write("more.refs.bib", _bib("inA"))
        _, _, payload = self._audit()
        dupes = [f for f in payload["findings"] if f["id"] == "bib_duplicate_key"]
        self.assertEqual([f["evidence"]["citation_key"] for f in dupes], ["inA"])
        self.assertEqual(len(dupes[0]["evidence"]["files"]), 2)

    def test_supplement_bibliography_is_read(self):
        self._main(r"\citet{inA}.", bibs="a")
        self._write("a.bib", _bib("inA"))
        self._write("supplement.tex", "\\begin{document}\n\\citet{inS}\n"
                    "\\bibliography{supp}\n\\end{document}\n")
        self._write("supp.bib", _bib("inS"))
        _, missing, _ = self._audit(supplement=True, mode="separate-self-contained")
        self.assertEqual(missing, [])

    def test_nocite_counts_as_use(self):
        self._main(r"\citet{inA}\nocite{inB}", bibs="a")
        self._write("a.bib", _bib("inA", "inB", "inC"))
        _, _, payload = self._audit()
        self.assertEqual(_ids(payload, "unused_bib_entry"), ["inC"])

    def test_nocite_star_uses_every_entry(self):
        self._main(r"\citet{inA}\nocite{*}", bibs="a")
        self._write("a.bib", _bib("inA", "inB", "inC"))
        _, _, payload = self._audit()
        self.assertEqual(_ids(payload, "unused_bib_entry"), [])

    def test_undefined_nocite_key_warns(self):
        self._main(r"\citet{inA}\nocite{ghost}", bibs="a")
        self._write("a.bib", _bib("inA"))
        code, _, payload = self._audit()
        self.assertEqual(_ids(payload, "missing_nocite_key"), ["ghost"])
        self.assertEqual(code, 0)  # WARN, never a FAIL


class NatbibCiteFamilyTest(_TempPaperTest):
    """Every natbib command that takes keys is a citation (script 1.3.0)."""

    def test_find_cites_natbib_forms(self):
        src = (r"\cite{k1} \citet*{k2} \citep[e.g.][p.~3]{k3, k4} \citealt{k5} "
               r"\citealp[see][]{k6} \citeauthor{k7} \citefullauthor{k8} \citeyear{k9} "
               r"\citeyearpar{k10} \citenum{k11} \citetalias{k12} \citepalias{k13} "
               r"\Citet{k14} \Citep{k15} \Citealt{k16} \Citealp{k17} \Citeauthor*{k18} "
               r"\citetext{not a key} \nocite{k19} \citep [x]{k20}")
        keys = [k for k, _ in latex_audit.find_cites(src)]
        self.assertEqual(keys, [f"k{i}" for i in range(1, 19)] + ["k20"])

    def test_citealp_key_checked_and_citeauthor_counts_as_use(self):
        self._write("main.tex", _JASA_PREAMBLE + r"\citealp{ghost} \citeauthor{inB}"
                    + "\n\\bibliography{a}\n\\end{document}\n")
        self._write("a.bib", _bib("inB"))
        code, missing, payload = self._audit()
        self.assertEqual(missing, [("missing_citation_key", "ghost")])
        self.assertEqual(code, 1)
        self.assertEqual(_ids(payload, "unused_bib_entry"), [])


def _build_parser():
    """Mirror the argparse setup in latex_audit.main so tests can call run_audit directly."""
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--main", required=True)
    p.add_argument("--supplement", default=None)
    p.add_argument("--supplement-mode", default="none")
    p.add_argument("--venue", default="none")
    p.add_argument("--compile", default="auto")
    p.add_argument("--json-out", default=None)
    p.add_argument("--md-out", default=None)
    return p


if __name__ == "__main__":
    unittest.main()
