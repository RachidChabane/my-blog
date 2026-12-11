---
translationKey: critic-vs-budget-matched-best-of-n
lang: en
slug: does-your-critic-beat-best-of-n-at-equal-cost
title: Does your critic beat best-of-n at equal cost?
publishDate: 11-12-2026
tags:
- evaluation
- agentic-coding
category: essays
difficulty: 3
sources:
- label: 'Beyond Passing Tests: Controlled Re-evaluation of Techniques for LLM-Generated
    Code Quality (arXiv)'
  url: https://arxiv.org/abs/2610.38977
  date: 28-10-2026
- label: Engineering Reliable Coding Agents (arXiv)
  url: https://arxiv.org/abs/2608.13867
  date: 14-08-2026
contentHash: sha256:82a0d9d5984aa8ed
publishState: published
---


Before I merge a critic, a repair loop or a reranker, I want to know whether it beats plain best-of-n at the same cost. A controlled re-evaluation of 66 code-quality techniques found that 1 beat best-of-n on its primary target beyond the 95% interval [s1]. The other 65 are what your critic probably looks like.

## Why a before/after chart overstates the stage

The usual way to justify such a stage is a two-bar chart: pipeline without the stage, pipeline with it, second bar higher. That chart confounds two things. The stage brings a technique, and it also brings extra inference: more calls, more candidates, more chances for one of them to be right. Plain best-of-n gets all of that for free, with no new component to maintain.

So I price the stage by its margin over best-of-n at the same spend, since a single shot is too easy to beat. The 66-technique study asks exactly that question and reports a margin that clears the 95% interval for one technique only [s1]. Unless the stage shows otherwise, assume the bar rose because you paid for more samples.

The check is cheap to state. Count what the new stage costs per task (calls, tokens, wall clock), then give the old pipeline that same budget as plain sampling plus whatever selector it already had.

```sh
# arm A: single shot (what the before/after chart compares against)
# arm B: pipeline + critic            -> cost per task = C
# arm C: best-of-n, n chosen so that cost per task = C
# keep the critic only if B beats C beyond noise, on the same task set
```

If B and C overlap, the critic has no quality case for merging.

## When the critic brings new information

A good critic can be more than a resampler. A repair loop that reads a failing test's traceback knows something the generator did not, and ten more draws from the generator cannot supply that. So the rule covers stages whose only input is the same generator's output, judged by the same kind of model. A stage that injects external ground truth (executed tests, a schema validator, retrieval, a type checker) should be judged on the information it adds, and there the matched baseline is a sanity check rather than the whole argument.

There is a catch on the other side. Best-of-n needs a selector, and you only get a cheap one where some verifier exists, which is also where critics are most legitimate. Without any verifier, the baseline degrades to majority vote or a model-as-judge, and you are comparing one model-judged stage with another. I have not run this comparison on a real pipeline, so I cannot tell you how often that case dominates in practice.

That result is one study's, on its tasks and its model generation. Best-of-n gets more efficient as the generator improves, so I rerun the comparison whenever the generator changes.

## Measure at the end of the pipeline

A paper on engineering reliable coding agents observes that improvements at one layer often fail to propagate to end-to-end outcomes [s2]. A stage can beat its matched baseline on its own metric, such as the fraction of flagged bugs that were real, and still leave the final result where it was. So I score the matched comparison on what ships, a finished task or a merged patch.

A stage that loses there can still win on cost per correct answer or on latency. Report those numbers.
