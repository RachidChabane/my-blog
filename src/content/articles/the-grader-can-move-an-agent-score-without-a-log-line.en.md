---
translationKey: grader-errors-silently-move-agent-scores
lang: en
slug: the-grader-can-move-an-agent-score-without-a-log-line
title: The grader can move an agent score without a log line
publishDate: 08-12-2026
tags:
- agents
- evaluation
category: essays
difficulty: 3
sources:
- label: Silent Instrument Errors Reorder Agent Leaderboards (arXiv 2611.04399)
  url: https://arxiv.org/abs/2611.04399
  date: 03-11-2026
- label: 'When Agent Evaluation Becomes Unreliable: oracle failures (arXiv 2610.16067)'
  url: https://arxiv.org/abs/2610.16067
  date: 12-10-2026
contentHash: sha256:506cebac471b1b52
publishState: published
---


Before you trust a public agent benchmark ranking, re-grade some of its episodes yourself, because the grader is a component that can be wrong without telling anyone. Two recent preprints document exactly that, and the sizes are not small.

One traces a score gap to the grader: a mode check that misreads four files collapses their scores by 59 to 82 points while printing no error [s1].

## What the two preprints show

The other looks at oracles, the checks that decide whether an episode passed. On database tasks, passes fall from 4,194 to 2,883 over 4,320 episodes once the failures are corrected [s2]. The correction is not uniform: it removes 24 to 34 points per agent and changes the highest point estimate. So the agent at the top of the table is not the same agent once the instrument is fixed.

In both cases the harness ran to completion and a score came out. Whatever monitoring you have on a benchmark run (exit codes, timeouts, tracebacks) watches the agent and the runner, not the step that turns an episode into a score. Neither fault would have shown up in a standard run.

That is what seems new to me next to the usual harness stories, which change what the agent does. Here the behavior is identical and what gets recorded moves. You can test it directly: keep the episodes frozen, swap only the grader, and any movement in the score is the instrument. A harness comparison cannot isolate that.

## What I would do with this

Put the before and after re-grade diff on the list of things you ask for when adopting a benchmark, next to the leaderboard position. Keep the raw episodes, run an independent check over a sample, and report how far the scores move.

Do not re-run the grader only on the episodes that failed, even though those are the ones you suspect: that finds strict graders and misses lenient ones. A mode check that wrongly fails a file deflates a score; a leaky oracle that wrongly passes one inflates it, and an audit of failures alone never looks there. The oracle paper's drop from 4,194 to 2,883 passes [s2] shows that direction exists. So sample both passed and failed episodes, and split by task so one easy task family does not dominate the draw.

Then use the diff as a yardstick. If the gap between first and second place on a leaderboard is smaller than the shift you measured when re-grading, call the ranking unresolved and say so. In the oracle case the shift was large enough to change the top estimate [s2].

## What two cases do not tell you

"Check your instruments" is advice nobody disputes, and two preprints are two anecdotes. They show that silent grader error is possible and how large it can get; they say nothing about how often it happens across benchmarks. I would not quote them as a failure rate, and neither does this post. A team that believes grader noise is small next to the gaps between agents can test that belief with one afternoon of re-grading.

The audit is not free, and the papers do not say how big a sample is enough. If you cannot trust the grader, you need a second opinion from a human or a different checker, and that costs. I have not run this, and I do not know the right sample size. I would start small, stratified, and let the first diff tell me whether to go bigger.
