#!/usr/bin/env python3
"""
Grounded or Not — Deterministic Claim Verification Checker.

Compares an AI-generated answer against a reference policy document and
classifies each sentence/claim as SUPPORTED, PARTIALLY_SUPPORTED,
CONTRADICTED, or UNSUPPORTED using deterministic lexical, numeric,
and negation checks (zero external dependencies).
"""

import argparse
import json
import re
import sys
from typing import Dict, List, Optional, Tuple


STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when",
    "at", "by", "for", "with", "about", "against", "between", "into",
    "through", "during", "before", "after", "above", "below", "to", "from",
    "up", "down", "in", "out", "on", "off", "over", "under", "again",
    "further", "once", "here", "there", "where", "why", "how", "all", "any",
    "both", "each", "few", "more", "most", "other", "some", "such", "only",
    "own", "same", "so", "than", "too", "very", "s", "t", "can", "will",
    "just", "should", "now", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "having", "do", "does", "did", "doing",
    "of", "it", "its", "this", "that", "these", "those", "you", "your",
    "we", "our", "they", "their", "as", "also", "may", "please"
}

NEGATION_WORDS = {
    "no", "not", "never", "none", "nobody", "nothing", "neither", "nowhere",
    "cannot", "cant", "can't", "dont", "don't", "doesnt", "doesn't",
    "didnt", "didn't", "wont", "won't", "wouldnt", "wouldn't", "shouldnt",
    "shouldn't", "isnt", "isn't", "arent", "aren't", "without", "non"
}


def split_sentences(text: str) -> List[str]:
    """Split text into clean sentences/claims."""
    if not text or not text.strip():
        return []
    raw_sentences = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [s.strip() for s in raw_sentences if s.strip()]


def tokenize(text: str) -> List[str]:
    """Extract lowercase alphanumeric tokens."""
    return re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", text.lower())


def normalize_token(tok: str) -> str:
    """Lightweight suffix stemming for deterministic lexical matching."""
    if len(tok) <= 3 or tok.isdigit():
        return tok
    for suffix in ("ing", "ed", "es", "s", "ly"):
        if tok.endswith(suffix) and len(tok) - len(suffix) >= 3:
            return tok[: -len(suffix)]
    return tok


def content_tokens(text: str) -> set:
    """Return normalized content words excluding stopwords and negations."""
    tokens = tokenize(text)
    return {
        normalize_token(t)
        for t in tokens
        if t not in STOPWORDS and t not in NEGATION_WORDS
    }


def extract_numbers(text: str) -> set:
    """Extract numeric values (days, percentages, currency amounts, etc.)."""
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def has_negation(text: str) -> bool:
    """Detect explicit negation markers in a sentence."""
    tokens = set(tokenize(text))
    return bool(tokens & NEGATION_WORDS)


def score_claim_against_sentence(claim: str, ref_sentence: str) -> Tuple[float, Dict]:
    """Compute lexical overlap, numeric consistency, and polarity match."""
    claim_terms = content_tokens(claim)
    ref_terms = content_tokens(ref_sentence)

    if not claim_terms:
        return 0.0, {"overlap_ratio": 0.0, "matched_terms": [], "number_mismatch": False, "polarity_mismatch": False}

    matched = claim_terms & ref_terms
    overlap_ratio = len(matched) / len(claim_terms)

    claim_nums = extract_numbers(claim)
    ref_nums = extract_numbers(ref_sentence)
    number_mismatch = bool(claim_nums and not claim_nums.issubset(ref_nums))

    polarity_mismatch = has_negation(claim) != has_negation(ref_sentence)

    return overlap_ratio, {
        "overlap_ratio": round(overlap_ratio, 3),
        "matched_terms": sorted(matched),
        "number_mismatch": number_mismatch,
        "polarity_mismatch": polarity_mismatch,
    }


def verify_claim(claim: str, ref_sentences: List[str]) -> Dict:
    """Verify a single claim against all sentences in the reference text."""
    best_score = -1.0
    best_ref = ""
    best_meta: Dict = {}

    for ref_sent in ref_sentences:
        score, meta = score_claim_against_sentence(claim, ref_sent)
        if score > best_score:
            best_score = score
            best_ref = ref_sent
            best_meta = meta

    if best_score < 0.30 or not best_ref:
        verdict = "UNSUPPORTED"
        reason = "No matching policy statement found in reference document."
    elif best_meta.get("number_mismatch"):
        verdict = "CONTRADICTED"
        reason = f"Numeric value in claim does not match reference statement: '{best_ref}'"
    elif best_meta.get("polarity_mismatch") and best_score >= 0.45:
        verdict = "CONTRADICTED"
        reason = f"Negation/polarity conflicts with reference statement: '{best_ref}'"
    elif best_score >= 0.60 and not best_meta.get("polarity_mismatch"):
        verdict = "SUPPORTED"
        reason = "Claim terms and values align with reference statement."
    else:
        verdict = "PARTIALLY_SUPPORTED"
        reason = "Some keywords match the policy, but extra unverified details are present."

    return {
        "claim": claim,
        "verdict": verdict,
        "confidence_overlap": max(0.0, best_score),
        "evidence": best_ref if best_score >= 0.30 else None,
        "reason": reason,
    }


def check_groundedness(
    reference_text: str,
    answer_text: str,
    required_facts: Optional[List[str]] = None,
) -> Dict:
    """
    Evaluate an AI-generated answer against a reference document.

    Returns a structured dictionary with:
    - overall_verdict: SUPPORTED | PARTIALLY_SUPPORTED | UNSUPPORTED
    - claims: list of per-claim verdicts and evidence
    - missing_required_facts: optional list of unmentioned required policy facts
    """
    ref_sentences = split_sentences(reference_text)
    claims = split_sentences(answer_text)

    claim_results = [verify_claim(c, ref_sentences) for c in claims]
    verdicts = [r["verdict"] for r in claim_results]

    if not verdicts:
        overall = "UNSUPPORTED"
    elif all(v == "SUPPORTED" for v in verdicts):
        overall = "SUPPORTED"
    elif any(v == "SUPPORTED" for v in verdicts) or any(v == "PARTIALLY_SUPPORTED" for v in verdicts):
        overall = "PARTIALLY_SUPPORTED"
    else:
        overall = "UNSUPPORTED"

    missing_facts: List[str] = []
    if required_facts:
        answer_sentences = split_sentences(answer_text)
        for fact in required_facts:
            res = verify_claim(fact, answer_sentences)
            if res["verdict"] != "SUPPORTED":
                missing_facts.append(fact)

    return {
        "overall_verdict": overall,
        "total_claims": len(claim_results),
        "supported_count": sum(1 for v in verdicts if v == "SUPPORTED"),
        "unsupported_count": sum(1 for v in verdicts if v in ("UNSUPPORTED", "CONTRADICTED")),
        "claims": claim_results,
        "missing_required_facts": missing_facts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Grounded or Not: Check whether an AI answer is grounded in a reference document."
    )
    parser.add_argument("--reference", "-r", help="Reference policy text or path to .txt file")
    parser.add_argument("--answer", "-a", help="AI answer text or path to .txt file")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run built-in example cases (supported, unsupported, in-between)",
    )
    args = parser.parse_args()

    if args.demo or (not args.reference and not args.answer):
        from examples import EXAMPLE_CASES, REFERENCE_POLICY

        print("=== Grounded or Not: Built-in Demo Cases ===\n")
        for case in EXAMPLE_CASES:
            result = check_groundedness(
                REFERENCE_POLICY,
                case["answer"],
                required_facts=case.get("required_facts"),
            )
            print(f"Case: {case['name']} (Expected: {case['expected_overall']})")
            print(f"Overall Verdict: {result['overall_verdict']}")
            for item in result["claims"]:
                print(f"  - [{item['verdict']}] {item['claim']}")
                if item["evidence"]:
                    print(f"      Evidence: {item['evidence']}")
                else:
                    print(f"      Note: {item['reason']}")
            if result["missing_required_facts"]:
                print(f"  Missing Required Facts: {result['missing_required_facts']}")
            print()
        return 0

    if not args.reference or not args.answer:
        parser.error("Both --reference and --answer are required unless --demo is specified.")

    ref_text = args.reference
    ans_text = args.answer

    try:
        with open(ref_text, "r", encoding="utf-8") as f:
            ref_text = f.read()
    except OSError:
        pass

    try:
        with open(ans_text, "r", encoding="utf-8") as f:
            ans_text = f.read()
    except OSError:
        pass

    output = check_groundedness(ref_text, ans_text)
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
