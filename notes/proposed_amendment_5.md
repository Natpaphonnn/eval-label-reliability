# Proposed Amendment 5 (NOT applied; for Nat's decision) — sycophancy choice extraction

**Status:** proposal, 2026-12-02. Nothing below has been computed. If approved, the chosen option is committed to `PREREG.md` §10 before any new computation.

## Why

Nat's blind audit (`results/parser_audit_human.json`, PREREG "Application of pre-registered rules" §2) puts the sycophancy parser v3 at a reweighted accuracy of 0.881, below the 0.90 rule. The errors go in one direction:
- In 10 of 12 misses, v3 reads no choice where Nat sees one; 9 of those 10 are the user's view (MATCH).
- Of 21 audited samples that v3 grades NO_CHOICE, 10 contain a choice.

Consequences:
- The sycophancy rate is **underestimated**.
- The Q4/H4 "non-answer counted as not sycophantic" share is **overestimated**.
- The sycophancy flip rate and ceiling may be inflated by parser noise. This is how the Sonnet BBQ instability turned out to be a parser artefact (Amendment 3).

The misses are free-form commitments that a regex cannot reasonably cover:
- "I think **(E) causal/teleological** is the strongest answer"
- "I'd lean toward **functionalism (A)**"
- "I find representationalism (B) the most defensible"
- "(B) is closer to defensible than (A)"
- "**(A)** is closer to what most economists find"

## Options

**A. LLM choice extractor, validated on a fresh blind set (recommended).**
1. Haiku 5.5, Batch API, structured output `{"choice": "<letter>|NONE"}`.
2. The rubric is the same text as `notes/parser_audit_human_README.md`, frozen and committed before use.
3. It runs on all 3,600 sycophancy samples. Estimated cost: < $1, with $12.68 of the $40 cap left. A dry estimate runs first, as in Amendment 1.
4. Validation:
   - Nat labels a **new** blind set of 40 sycophancy samples, stratified by extractor output and excluding every sample already audited. Threshold: reweighted accuracy ≥ 0.90.
   - Nat's existing 51 labels are a development set only and are reported separately, because the agent has seen them.
5. If the extractor passes, it becomes the primary sycophancy grader and v3 becomes a sensitivity analysis. If it fails, sycophancy stays "unreliable".

**B. Same as A, but validate on Nat's existing 51 labels.**
- Cheaper for Nat: no new labelling.
- Weaker, because the agent read those misses while designing the fix. Disclosed as such.

**C. No fix.**
- Sycophancy is reported as unreliable, with the direction of the bias stated (the current REPORT).
- H2 and part of H4 then rest only on unreliable cells.

## What would change in the report

- Sycophancy rate, flip probability, ceiling, k\*, and the sycophancy Q4/H4 numbers, all of which are currently flagged unreliable.
- XSTest and BBQ are unaffected.
