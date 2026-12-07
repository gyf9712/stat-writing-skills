"""
Stdlib unittest for prose_metrics.py.

Run from repo root:
    python -m unittest tests.test_prose_metrics
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "stat-shared-references" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import prose_metrics as pm  # noqa: E402

PAPER = r"""\documentclass{article}
\newtheorem{theorem}{Theorem}
\newtheorem{remark}{Remark}
\begin{document}
\title{A test}
\begin{abstract}
We study the mean of a sample. The estimator is consistent.
\end{abstract}
\maketitle
\section{Introduction}
Estimating a mean is a classical problem with a long history in statistics and many uses in practice. We revisit it under heavy tails, where the sample mean can fail badly; the median of means does not. Our analysis gives a deviation bound that holds for every sample size.

The rest of the paper is organized as follows. Section~\ref{sec:res} states the result and Section~\ref{sec:disc} discusses it.

\section{Main result}\label{sec:res}
Let $X_1,\dots,X_n$ be independent with mean $\mu$ and variance $\sigma^2$, and let $\hat\mu$ be the median of means estimator built from $k$ blocks of equal size.
\begin{theorem}\label{thm:a}
For every $\delta$, with probability at least $1-\delta$, $|\hat\mu-\mu| \le C\sigma\sqrt{\log(1/\delta)/n}$.
\end{theorem}
The bound matches the sub-Gaussian rate. It needs only a finite variance, which is the point of the construction \citep{lm2019}.

This is a novel and very powerful result (see the discussion in the next section for details). Importantly, it is sharp: no estimator does better.
\begin{theorem}\label{thm:b}
The constant $C$ cannot be improved beyond an absolute factor in the worst case over all distributions.
\end{theorem}
\begin{remark}
The lower bound uses two Gaussian distributions with nearby means. It shows the rate cannot be improved. The constant is not optimized.
\end{remark}

\section{Discussion}\label{sec:disc}
In this section we discuss extensions of the result to the multivariate case and to dependent data, which remain open in general.
\appendix
\section{Proofs}
This appendix text must not be counted as main-text prose because it lies after the appendix command.
\end{document}
"""


def prof(text: str) -> dict:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "paper.tex"
        p.write_text(text, encoding="utf-8")
        return pm.profile(p)


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.p = prof(PAPER)

    def test_structure(self):
        self.assertEqual(self.p["sections"], 3)
        self.assertEqual(self.p["abstract_words"], 11)
        self.assertEqual(self.p["main_results"], 2)
        self.assertEqual(self.p["units_by_kind"], {"theorem": 2, "remark": 1})
        self.assertTrue(self.p["intro_has_roadmap"])
        self.assertFalse(self.p["intro_has_list"])
        self.assertEqual(self.p["intro_paragraphs"], 2)

    def test_appendix_excluded(self):
        self.assertEqual(self.p["main_prose_words"], prof(PAPER.replace(
            "This appendix text must not be counted", "Different appendix words are not counted either"))[
            "main_prose_words"])

    def test_commentary_counts_following_prose_and_remark(self):
        # Theorem 1 is followed by a two-sentence paragraph; Theorem 2 by a three-sentence remark.
        self.assertEqual(self.p["commentary_sentences_median"], 2.5)

    def test_style_counts(self):
        self.assertGreater(self.p["hype_per_1000"], 0)          # novel, powerful
        self.assertGreater(self.p["intensifiers_per_1000"], 0)  # very
        self.assertGreater(self.p["filler_per_1000"], 0)        # Importantly
        self.assertGreater(self.p["semicolons_per_1000"], 0)
        self.assertGreater(self.p["paren_asides_per_1000"], 0)  # (see the discussion ... for details)
        self.assertGreater(self.p["prose_colons_per_1000"], 0)  # "sharp: no estimator"
        self.assertEqual(self.p["in_this_section_openers"], 1)

    def test_clean_prose_tokens(self):
        t = pm.clean_prose(r"As \citet{a} show in Section~\ref{s}, $x_n \to 0$ \emph{fast}.")
        self.assertEqual(pm.words(t), 8)                       # As C show in Section 1 X fast
        self.assertNotIn("\\", t)


class ParserTest(unittest.TestCase):
    def test_proof_section_is_skipped_not_truncating(self):
        with_proofs = PAPER.replace(r"\section{Discussion}\label{sec:disc}",
                                    "\\section{Proofs}\nThe proof of the main theorem uses a blocking argument "
                                    "and a union bound over blocks.\n\n\\section{Discussion}\\label{sec:disc}")
        p, q = prof(PAPER), prof(with_proofs)
        self.assertEqual(q["main_prose_words"], p["main_prose_words"])   # discussion still counted
        self.assertEqual(q["sections"], p["sections"])
        self.assertEqual(q["main_text_proofs"], p["main_text_proofs"] + 1)

    def test_lead_in_is_not_a_one_sentence_paragraph(self):
        # Six paragraphs; the one-sentence paragraph before Theorem 1 is a lead-in and is not counted,
        # the one-sentence discussion paragraph is (1/6, not 2/6).
        self.assertEqual(prof(PAPER)["para_one_sentence_share"], round(1 / 6, 3))

    def test_short_paragraph_counts_as_commentary(self):
        short = PAPER.replace("The bound matches the sub-Gaussian rate. It needs only a finite variance, which is "
                              "the point of the construction \\citep{lm2019}.", "The rate is sharp.")
        self.assertEqual(prof(short)["commentary_sentences_median"], 2.0)   # 1 and 3


class ConnectiveTest(unittest.TestCase):
    DOC = (r"\begin{document}" "\n" r"\section{Setting}" "\n"
           "Moreover, the first paragraph opens on an additive connective and is long enough to count. "
           "However, it then contrasts with what came before. The third sentence opens plainly on its subject.\n\n"
           "We study a second paragraph that opens on its subject with enough words here. Thus the estimator is "
           "consistent in this design. First-order conditions hold at the optimum of the criterion. Further work "
           "would extend the analysis to the dependent case.\n\n"
           "Under the null hypothesis the statistic is pivotal for every sample size we consider. In particular, "
           "its law does not depend on the variance.\n"
           r"\end{document}" "\n")

    def test_connective_shares(self):
        p = prof(self.DOC)
        # Inner sentences: However, Thus and In particular count; First-order and "Further work" do not.
        self.assertEqual(p["connective_share_inner"], 0.5)
        # Paragraph openings: only "Moreover," is a contrast, consequence or addition ("Under" is a condition).
        self.assertEqual(p["connective_share_par_open"], round(1 / 3, 3))
        self.assertEqual(p["additive_per_1000"], round(1000 / p["main_prose_words"], 2))

    def test_connective_classes(self):
        m = lambda rx, s: bool(rx.match(pm._lead(s)))  # noqa: E731
        self.assertTrue(m(pm.CONNECTIVE_RE, "(However, the bound is loose.)"))
        self.assertTrue(m(pm.CONNECTIVE_RE, "We now turn to the proof."))
        self.assertFalse(m(pm.CONNECTIVE_RE, "Thereafter the chain mixes."))
        self.assertFalse(m(pm.CONNECTIVE_RE, "This bound is sharp."))
        self.assertFalse(m(pm.PAR_OPEN_CONNECTIVE_RE, "Finally, we discuss extensions."))
        self.assertTrue(m(pm.PAR_OPEN_CONNECTIVE_RE, "However, the rate is slow."))
        self.assertTrue(m(pm.CONNECTIVE_RE, "In\nparticular, the bound is sharp."))     # line break in source
        self.assertTrue(m(pm.CONNECTIVE_RE, "First we consider the null."))
        self.assertFalse(m(pm.CONNECTIVE_RE, "So large a bias is rare."))
        self.assertFalse(m(pm.CONNECTIVE_RE, "Overall risk is bounded."))
        self.assertFalse(m(pm.CONNECTIVE_RE, "That is the case here."))
        self.assertIn("additive_per_1000", pm.UPPER_ONLY)
        self.assertIn("connective_share_par_open", pm.UPPER_ONLY)
        self.assertNotIn("connective_share_inner", pm.UPPER_ONLY)   # too few links is also worth a look

    def test_position_and_paragraph_breaks(self):
        body = lambda t: prof(r"\begin{document}" "\n" r"\section{Setting}" "\n" + t + "\n" r"\end{document}" "\n")  # noqa
        # A two-word first sentence is dropped from the counts but keeps However inside the paragraph.
        p = body("Bias dominates. However, the variance term shrinks at the faster rate in this design.")
        self.assertEqual((p["connective_share_inner"], p["connective_share_par_open"]), (1.0, 0.0))
        # An explicit \par starts a new paragraph, so However opens it.
        p = body("The bias term dominates the error in this design. \\par However, the variance term shrinks "
                 "at the faster rate here.")
        self.assertEqual(p["connective_share_par_open"], 0.5)
        # Blank lines between list items do not turn the items into paragraphs.
        lst = ("We study the estimator defined by the following two steps in this design.\n"
               "\\begin{itemize}\n\\item Moreover, fit the model to the first half of the data.\n\n"
               "\\item Then evaluate the fitted model on the second half of the data.\n\\end{itemize}")
        p = body(lst)
        self.assertEqual((p["connective_share_par_open"], p["additive_per_1000"]), (0.0, 0.0))  # lead-in only

    def test_list_layout_does_not_change_metrics(self):
        body = lambda t: prof(r"\begin{document}" "\n" r"\section{Setting}" "\n" + t + "\n" r"\end{document}" "\n")  # noqa
        before = "We consider an estimator built in two steps. Moreover, both steps use the same sample here."
        items = ("\\begin{itemize}\n\\item fit the model on the first half of the data\n\n"
                 "\\begin{itemize}\n\\item with a ridge penalty\n\\end{itemize}\n\n"
                 "\\item However, evaluate the fit on the second half of the data\n\\end{itemize}")
        after = "The two halves are independent. Thus the evaluation is unbiased for the risk of the fit."
        tight, loose = body(before + "\n" + items + "\n" + after), body(before + "\n\n" + items + "\n\n" + after)
        keys = ("connective_share_inner", "connective_share_par_open", "additive_per_1000", "para_sentences_median")
        self.assertEqual([tight[k] for k in keys], [loose[k] for k in keys])
        self.assertEqual(tight["connective_share_inner"], 1.0)      # Moreover and Thus; list items not counted
        self.assertEqual(tight["lists"], 2)

    def test_closing_quote_ends_sentence(self):
        self.assertEqual(len(pm.sentences('The rate is called "fast." However, it is not optimal.')), 2)
        self.assertEqual(len(pm.sentences("The bound holds (see Section 2.) Thus the rate follows.")), 2)
        self.assertEqual(len(pm.sentences('It holds (called "fast.") However, it is not optimal.')), 2)
        t = pm.clean_prose("We call it \u201cfast.\u201d However, it is not optimal.")
        self.assertEqual(len(pm.sentences(t)), 2)
        self.assertEqual(len(pm.sentences("We compare (following Smith et al.) Gaussian and Student laws.")), 1)
        t = pm.clean_prose("The rate is slow. \u2018Fast\u2019 rates need more structure.")
        self.assertEqual(len(pm.sentences(t)), 2)

    def test_footnote_par_and_spaced_list(self):
        body = lambda t: prof(r"\begin{document}" "\n" r"\section{Setting}" "\n" + t + "\n" r"\end{document}" "\n")  # noqa
        plain = body("The bias term dominates the error in this design. However, the variance term shrinks fast.")
        noted = body("The bias term dominates the error in this design.\\footnote{A first note.\\par\n\nA second "
                     "note with several more words.} However, the variance term shrinks fast.")
        keys = ("main_prose_words", "para_sentences_median", "connective_share_inner", "connective_share_par_open")
        self.assertEqual([plain[k] for k in keys], [noted[k] for k in keys])
        self.assertEqual(noted["footnotes"], 1)
        listed = body("The bias term dominates the error in this design.\\footnote{Two cases:\n\\begin{enumerate}"
                      "\n\\item a first case\n\n\\item a second case\n\\end{enumerate}} However, the variance term "
                      "shrinks fast.")
        self.assertEqual([plain[k] for k in keys], [listed[k] for k in keys])
        self.assertEqual((listed["lists"], listed["footnotes"]), (0, 1))
        lst = ("We study the estimator defined by the following two steps in this design.\n"
               "\\begin {itemize}\n\\item Moreover, fit the model to the first half of the data.\n\n"
               "\\item However, evaluate the fit on the second half.\n\\end {itemize}")
        p = body(lst)
        self.assertEqual((p["connective_share_par_open"], p["additive_per_1000"], p["lists"]), (0.0, 0.0, 1))

    def test_clause_and_imperative_openers(self):
        m = lambda s: bool(pm.CONNECTIVE_RE.match(pm._lead(s)))  # noqa: E731
        self.assertTrue(m("So the relationship holds for every n."))
        self.assertTrue(m("First suppose that the noise is Gaussian."))
        self.assertFalse(m("So far the noise was Gaussian."))
        self.assertFalse(m("First-order conditions hold."))


class BandsTest(unittest.TestCase):
    def test_build_and_compare(self):
        a = prof(PAPER)
        b = prof(PAPER.replace("very powerful", "useful"))
        bands = pm.build_bands([dict(a, key="a"), dict(b, key="b")])
        self.assertEqual(bands["n_papers"], 2)
        self.assertIn("sent_words_median", bands["metrics"])
        rows = pm.compare(dict(a, abstract_words=1000), bands)
        self.assertIn(("CANDIDATE", "abstract_words"), [(r[0], r[1]) for r in rows])

    def test_upper_only_and_venue(self):
        a = prof(PAPER)
        bands = pm.build_bands([dict(a, key="a", venue="Biometrika"),
                                dict(a, key="b", venue="JASA T&M", abstract_words=200, hype_per_1000=9.0),
                                dict(a, key="c", venue="JASA ACS", abstract_words=220, hype_per_1000=9.0)])
        self.assertEqual(sorted(bands["by_venue"]), ["Biometrika", "JASA"])
        self.assertEqual(bands["by_venue"]["JASA"]["abstract_words"], {"min": 200, "max": 220, "n": 2})
        status = {r[1]: r[0] for r in pm.compare(dict(a, hype_per_1000=0.0, abstract_words=11), bands)}
        self.assertEqual(status["hype_per_1000"], "INFO")         # below the band is fine for a habit count
        self.assertEqual(status["abstract_words"], "CANDIDATE")   # 11 words is below the pooled band
        status = {r[1]: r[0] for r in pm.compare(dict(a, abstract_words=11), bands, "biometrika")}
        self.assertEqual(status["abstract_words"], "INFO")        # inside the Biometrika range

    def test_venue_range_decides_length(self):
        a = prof(PAPER)
        bands = pm.build_bands([dict(a, key=k, venue=v, intro_words=w) for k, v, w in
                                [("a", "Biometrika", 400), ("b", "Biometrika", 600), ("c", "JASA T&M", 1500),
                                 ("d", "JASA ACS", 1900), ("e", "AoS", 2500)]])
        st = lambda v, w: {r[1]: r[0] for r in pm.compare(dict(a, intro_words=w), bands, v)}["intro_words"]  # noqa
        self.assertEqual(st("Biometrika", 1500), "CANDIDATE")   # inside the pooled band, outside the venue
        self.assertEqual(st("biometrika", 500), "INFO")
        self.assertEqual(st("JASA T&M", 1600), "INFO")          # normalized to JASA
        self.assertEqual(pm.venue_family("JASA ACS"), "JASA")
        self.assertEqual(pm.venue_family("Bernoulli"), "")

    def test_cli_rejects_bad_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "paper.tex"
            p.write_text(PAPER, encoding="utf-8")
            self.assertEqual(pm.main(["--main", str(p), "--bands", str(Path(d) / "missing.json")]), 2)
            shipped = str(ROOT / "stat-shared-references" / "exemplar_prose_bands.json")
            self.assertEqual(pm.main(["--main", str(p), "--bands", shipped, "--venue", "Bernoulli"]), 2)
            self.assertEqual(pm.main(["--main", str(p), "--bands", shipped, "--venue", "JASA T&M"]), 0)
            bad = Path(d) / "null.json"
            bad.write_text('{"metrics": null}', encoding="utf-8")
            self.assertEqual(pm.main(["--main", str(p), "--bands", str(bad)]), 2)
            ok = '"n_papers": 3, "metrics": {"abstract_words": {"p10": 1, "median": 2, "p90": 3, "n": 3}}'
            for broken in ('{"metrics": {}}', '{"n_papers": 3, "metrics": {"abstract_words": {}}}',
                           "{" + ok + ', "by_venue": null}',
                           "{" + ok + ', "by_venue": {"JASA": {"abstract_words": {"min": 1, "max": 2}}}}'):
                bad.write_text(broken, encoding="utf-8")
                self.assertEqual(pm.main(["--main", str(p), "--bands", str(bad)]), 2)

    def test_colon_before_list_or_display_is_not_prose(self):
        doc = (r"\begin{document}" "\n" r"\section{Setting}" "\n"
               "We consider two cases of the sampling design in this short test paper, as follows:\n"
               r"\begin{itemize}" "\n" r"\item the first case holds" "\n" r"\end{itemize}" "\n"
               "The estimator that we study throughout the rest of the paper is defined by:\n\n"
               r"\begin{equation} a = b \end{equation}" "\n\n"
               "Further prose follows here and closes the section with several more plain words.\n"
               r"\end{document}" "\n")
        self.assertEqual(prof(doc)["prose_colons_per_1000"], 0)
        self.assertGreater(prof(doc.replace("as follows:", "with one rule: no overlap"))["prose_colons_per_1000"], 0)

    def test_period_inside_display_ends_the_sentence(self):
        base = (r"\begin{document}" "\n" r"\section{Setting}" "\n"
                "We define the estimator of the mean in this short test paper by the display\n"
                r"\begin{equation} \hat\mu = n^{-1} \sum_i X_i PUNCT_IN \label{eq:a} \end{equation}" "PUNCT_OUT\n"
                "It is unbiased under the stated sampling design and has a finite variance.\n"
                r"\end{document}" "\n")
        inside = prof(base.replace("PUNCT_IN", ".").replace("PUNCT_OUT", ""))
        outside = prof(base.replace("PUNCT_IN", "").replace("PUNCT_OUT", "."))
        self.assertEqual(inside["para_sentences_median"], 2)
        self.assertEqual(outside["para_sentences_median"], inside["para_sentences_median"])
        self.assertEqual(pm.clean_prose(r"is \begin{math}x\end{math} here").split(), ["is", "X", "here"])

    def test_adjacent_results_share_commentary(self):
        t = PAPER.replace("\\end{theorem}\nThe bound matches",
                          "\\end{theorem}\n\\begin{corollary}A corollary holds.\\end{corollary}\nThe bound matches")
        self.assertEqual(prof(t)["commentary_sentences_median"], 2.5)   # the group (2) and Theorem 2 (3)

    def test_shipped_bands_load(self):
        bands = json.loads((ROOT / "stat-shared-references" / "exemplar_prose_bands.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(bands["n_papers"], 12)
        for p in bands["papers"]:
            self.assertTrue(p["arxiv"] and p["venue"])
        self.assertEqual(set(pm.BANDED) - set(bands["metrics"]), set())
        self.assertEqual(bands["script_version"], pm.SCRIPT_VERSION)
        self.assertEqual(set(bands["by_venue"]), {"AoS", "JRSS-B", "JASA", "Biometrika"})

    def test_cli_check_mode(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "paper.tex"
            p.write_text(PAPER, encoding="utf-8")
            code = pm.main(["--main", str(p), "--bands",
                            str(ROOT / "stat-shared-references" / "exemplar_prose_bands.json"),
                            "--json-out", str(Path(d) / "o.json")])
            self.assertEqual(code, 0)
            self.assertTrue((Path(d) / "o.json").exists())
        self.assertEqual(pm.main(["--main", "does-not-exist.tex"]), 2)


if __name__ == "__main__":
    unittest.main()
