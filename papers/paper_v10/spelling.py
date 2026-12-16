# -*- coding: utf-8 -*-
"""American spelling for every word the paper prints (IEEE style; third review, point 13).

ieee.Paper.run() passes all body text, headings, captions and table cells through americanize(). The reference
list is exempt: a cited title is a quotation and keeps its published spelling. Code identifiers, data keys and
file names are never touched, because only rendered text goes through this function.
"""
import re

WORDS = {
    "defence": "defense", "defences": "defenses", "offence": "offense",
    "summariser": "summarizer", "summarisers": "summarizers", "summarise": "summarize", "summarised": "summarized",
    "summarises": "summarizes", "summarising": "summarizing", "summarisation": "summarization",
    "quantisation": "quantization", "quantised": "quantized", "randomisation": "randomization",
    "labelled": "labeled", "labelling": "labeling", "labeller": "labeler", "labellers": "labelers",
    "behaviour": "behavior", "behaviours": "behaviors", "colour": "color", "colours": "colors",
    "analyse": "analyze", "analysed": "analyzed", "analysing": "analyzing",
    "organisation": "organization", "organisations": "organizations",
    "unauthorised": "unauthorized", "authorised": "authorized",
    "modelling": "modeling", "modelled": "modeled", "licence": "license", "centre": "center", "centred": "centered",
    "favour": "favor", "favours": "favors", "favoured": "favored", "honour": "honor", "honours": "honors",
    "honoured": "honored", "recognise": "recognize", "recognised": "recognized", "recognises": "recognizes",
    "minimise": "minimize", "minimised": "minimized", "maximise": "maximize", "maximised": "maximized",
    "prioritise": "prioritize", "prioritised": "prioritized", "characterise": "characterize",
    "characterised": "characterized", "generalise": "generalize", "generalises": "generalizes",
    "generalised": "generalized", "emphasise": "emphasize", "realise": "realize", "realised": "realized",
    "utilise": "utilize", "normalise": "normalize", "normalised": "normalized", "standardise": "standardize",
    "standardised": "standardized", "optimise": "optimize", "optimised": "optimized", "anonymise": "anonymize",
    "anonymised": "anonymized", "catalogue": "catalog", "judgement": "judgment", "judgements": "judgments",
    "artefact": "artifact", "artefacts": "artifacts", "sceptical": "skeptical", "categorise": "categorize",
    "categorised": "categorized", "visualise": "visualize", "visualisation": "visualization",
    "specialise": "specialize", "specialised": "specialized", "criticise": "criticize",
    "hypothesise": "hypothesize", "parameterised": "parameterized", "tokenisation": "tokenization",
    "tokeniser": "tokenizer", "whilst": "while", "amongst": "among", "learnt": "learned", "programme": "program",
    "grey": "gray", "travelled": "traveled", "cancelled": "canceled", "signalled": "signaled",
    "totalling": "totaling", "fulfil": "fulfill", "practise": "practice", "neighbour": "neighbor",
    "endeavour": "endeavor", "labour": "labor",
}
_RX = re.compile(r"\b(" + "|".join(sorted(WORDS, key=len, reverse=True)) + r")\b", re.I)


def _case(src, dst):
    if src.isupper():
        return dst.upper()
    if src[0].isupper():
        return dst[0].upper() + dst[1:]
    return dst


def americanize(text: str) -> str:
    return _RX.sub(lambda m: _case(m.group(0), WORDS[m.group(0).lower()]), text)
