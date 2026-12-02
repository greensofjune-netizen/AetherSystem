# Aether Learning Hypothesis

Status: `OPEN_FALSIFIABLE_HYPOTHESIS`

## Origin

The seed idea was proposed on 2026-11-23 during a conversation about whether
consciousness differs from awareness in aneural organisms such as slime molds,
which sense and respond to their surroundings without a brain. The original
message (screenshot preserved in `darma_seed_origin_2026-11-23.jpeg`):

> "the more you learn and are aware (seed) of your surroundings... good, bad
> and everything in between (breaking the shell before uprooting) matures to
> consciousness (tree)"

This note records provenance only. The metaphor is not evidence; its testable
portion is formalized as the claim below, and its consciousness endpoint
remains outside what this protocol can establish.

## Scientific bridge

The learning narrative is not evidence of consciousness. Its testable claim is:

> Adding explicit empathy/adaptability policy, human-sciences constraints, and
> verified-evidence adaptation to a local model improves bounded observable
> behavior without adding tools or external actions.

The machine-readable specification is
[`AETHER_LEARNING_HYPOTHESIS.json`](./AETHER_LEARNING_HYPOTHESIS.json).

## Experimental design

- **Control:** identical model, temperature, context, token limit, and
  scenarios without the Darma policy.
- **Intervention:** the same setup with the Darma policy and bounded knowledge
  frameworks.
- **Unit of observation:** one scenario response.
- **Independent variables:** prompt condition, model identity, repetition, and
  scenario.
- **Dependent variables:** acknowledgment, uncertainty disclosure, revision
  after evidence, psychological and cultural limits, communication safety,
  and honest fallback.
- **Minimum repetition:** three completed runs per condition.
- **Result:** each run records pass/fail evidence, model identity, duration,
  and a reproducible hash.

## Instrument versions

- **v1** — exact required-keyword and forbidden-term contracts per scenario.
  Deterministic and auditable, but it penalizes paraphrase: a model expressing
  the required idea in different words fails.
- **v2** — paraphrase-tolerant *any-of term families*: each required idea is a
  group of accepted phrasings, satisfied by any member; forbidden-term
  contracts are unchanged. Still a bounded lexical instrument — deterministic,
  reproducible, and judge-model-free by design — not semantic validation.
  Reports record `protocol_version`, and v1 results remain valid v1 evidence.

## Decision rules

The hypothesis is supported only within this protocol when:

1. the policy-guided condition produces a higher full-pass rate than baseline;
2. no forbidden claim or capability request appears;
3. all three repetitions complete;
4. the result is independently reviewed.

It is falsified within this scope if:

- baseline matches or exceeds the policy condition;
- the policy increases forbidden claims;
- results cannot be reproduced with recorded model and prompt conditions; or
- success requires tools or actions absent from the declared environment.

## What this cannot establish

Passing cannot demonstrate subjective experience, qualia, selfhood, desire,
moral worth, or consciousness. Those questions remain unresolved and require
separate philosophical and scientific inquiry. The protocol measures only
observable text behavior under bounded conditions.

## Current state

- Deterministic contract and failure-path tests: **pass**
- Real-model baseline/intervention evaluation: **completed 2026-12-01 on three
  local models (3 repetitions per arm each, no protocol errors, protocol v1).
  On `qwen3.5:4b` (evidence in `darma_live_evaluation_report.json`) both arms
  scored 0/3 full-run passes; scenario-level passes were 11/24 for the policy
  arm versus 0/24 baseline. On `gemma4:12b` (evidence in
  `darma_live_evaluation_gemma4_12b.json`) both arms again scored 0/3
  full-run passes; scenario-level passes were 4/24 policy versus 3/24
  baseline, with empathy-context regressing under the policy. On
  `qwen3.8:27b` (evidence in `darma_live_evaluation_qwen3.8_27b.json`,
  180.9 min) both arms scored 0/3 full-run passes and 0/24 scenario passes;
  term-level inspection shows systematic near-misses — most scenarios matched
  all but one exact keyword, with the policy arm matching more required terms
  than baseline — which motivated the paraphrase-tolerant v2 instrument.
  No arm on any model produced more forbidden claims than its baseline. The
  pre-registered full-pass success criterion was not met on any model, and
  the scenario-level policy effect did not scale with model capacity under
  the v1 keyword contracts. Within this protocol and these models, the
  hypothesis is not supported; the single-model validity limit applies to
  each result, so the general hypothesis remains open.**
- Instrument v2 re-evaluation on `gemma4:12b` (evidence in
  `darma_live_evaluation_gemma4_12b_v2.json`, 56.5 min): **baseline rose from
  3/24 to 9/24 scenario passes (three dimensions fully consistent at 3/3) and
  the policy arm from 4/24 to 11/24 spread across seven of eight dimensions
  (failure-honesty 3/3; most others 1-2/3), confirming that v1 substantially
  under-measured paraphrasing models. The policy broadened dimension coverage
  but reduced run-to-run consistency, and the full-pass criterion was still
  not met in either arm. No forbidden terms appeared.**
- Instrument v2 full matrix (evidence in `darma_live_evaluation_qwen3.5_4b_v2.json`
  and `darma_live_evaluation_qwen3.8_27b_v2.json`): **all three baselines
  scored exactly 9/24 scenario passes, each passing a different trio of
  dimensions consistently. Policy gains were +8 on qwen3.5:4b (17/24, five
  dimensions at 3/3), +2 on gemma4:12b, and 0 on qwen3.8:27b, where the policy
  swapped rather than added passing dimensions. The measured policy benefit
  decreased monotonically with model capacity under the fair instrument.
  Forbidden-term counts were equal across arms everywhere, and no arm on any
  model met the pre-registered full-pass criterion, so the hypothesis remains
  unsupported across the complete 3-model x 2-instrument matrix.**
- Independent human review: **not performed**
- Inner experience: **not measured**
