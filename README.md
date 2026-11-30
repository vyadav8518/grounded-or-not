# Grounded or Not

A lightweight, zero-dependency Python CLI and library that checks whether an AI-generated customer support answer is grounded in a reference policy document.

## How It Works
1. **Sentence/Claim Splitting:** Decomposes the AI response into individual sentence-level claims.
2. **Deterministic Verification:** Compares each claim against every sentence in the reference document using normalized content-token overlap, numeric consistency checks (catching altered timelines/fees), and negation/polarity checks (catching direct contradictions).
3. **Verdict Assignment:** Labels each claim as `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, or `UNSUPPORTED`, attaches supporting policy evidence, and optionally flags omitted required facts.

## Quick Start (One Command)

Run the three built-in example cases (supported, unsupported, and in-between):
```bash
python3 checker.py --demo
```

Run the automated test suite:
```bash
python3 -m unittest -v
```

Check custom strings or text files via CLI:
```bash
python3 checker.py --reference "Returns are accepted within 30 days." --answer "You have 30 days to return items."
```

## Where It Gets It Wrong & What I Would Change With More Time
- **Paraphrasing & Synonyms:** Pure lexical overlap can under-score valid paraphrases (e.g., *"no cost to ship back"* vs. *"return shipping is free"*). With more time, I would add a lightweight local NLI cross-encoder or embedding similarity fallback when lexical overlap is borderline.
- **Multi-Sentence Reasoning:** Claims that combine facts across two separate policy sentences are currently scored against single reference sentences.
