---
translationKey: skillsbench-per-task-skill-gating-is-noise
lang: en
slug: judge-agent-skills-on-pooled-paired-runs
title: Judge agent skills on pooled paired runs
publishDate: 29-11-2026
tags:
- agentic-coding
- evaluation
category: essays
difficulty: 3
sources:
- label: SkillsBench (Li et al.)
  url: https://arxiv.org/abs/2602.12670
  date: 13-02-2026
- label: What Does Skill Lift Actually Measure? (Zhang and Long)
  url: https://arxiv.org/abs/2611.33943
  date: 25-11-2026
- label: Skill Availability and Presentation Granularity (Xu and Wu)
  url: https://arxiv.org/abs/2605.31408
  date: 29-05-2026
- label: SkillsBench (Li et al.), task-level analysis, full text
  url: https://arxiv.org/html/2602.12670v4
  date: 29-11-2026
contentHash: sha256:ff5fafcbbac991cc
publishState: published
---


If you drop an agent skill because it lost on a few benchmark tasks, you are acting on a difference that a handful of runs cannot resolve.

## What a handful of runs can resolve

You curate a skill library for a coding agent, you run a benchmark, you get a per-task table of deltas, you sort it, and the red rows at the bottom become a list of skills to prune. On SkillsBench the overall picture is good: curated skills take the average pass rate from 33.9% to 50.5%, a gain of 16.6 percentage points [s1]. Your eye still goes to the bottom of the table, where 13 of 87 tasks go negative once skills are loaded [s8].

People really do act on those rows. Later work already keeps or cuts skills on per-task gains [s2], and that habit is what Zhang and Long, two researchers outside the SkillsBench team, went after in a reanalysis posted this week.

The reanalysis splits that table finer, into cells of one task under one agent configuration. Each cell got at most three runs per condition, no task-level reduction survives multiple-testing correction, and 58% of cells could not have shown a decrease at all [s3]. Those are the cells where the runs without the skill had already failed every time, and a zero pass rate has nowhere to go. Whatever red you see comes from the remaining cells, where a single flaky run can move the delta.

Some skills surely hurt some tasks, you might say, and 13 red rows [s8] must mean something. Some may. With so few runs per cell, those rows carry no evidence either way. What would settle it is a better-powered rerun whose per-task losses survive correction, and if one appears, prune those skills for those tasks and I will happily eat this post.

You can see the size of the problem in a dozen lines. Take 87 tasks [s8] and the ceiling of three runs per arm [s3], give every task the same pass probability with and without the skill, and count how often the skill appears to hurt:

```python
import random

random.seed(7)
TASKS, RUNS = 87, 3   # task count, and the benchmark's ceiling of runs per arm
P_PASS = 0.5          # identical pass probability with and without the skill

def pass_rate() -> float:
    return sum(random.random() < P_PASS for _ in range(RUNS)) / RUNS

hurt = sum(1 for _ in range(TASKS) if pass_rate() < pass_rate())  # with-skill < without
print(f"{hurt} of {TASKS} tasks show a loss from a skill that does nothing")
```

With that seed it prints:

```text
29 of 87 tasks show a loss from a skill that does nothing
```

The skill in that script has zero effect by construction, and it still collects more red rows than SkillsBench's real table [s8]. Change `P_PASS` and `RUNS` and watch how slowly the count falls as you add runs.

## A gate that wins on shuffled labels

Once the prune list exists, the next step is usually a gate: a rule that decides, task by task, whether to load a skill at all. The obvious one keys on how the agent does on the task without the skill, its skill-free score. People check such a rule by replaying the logs they already have, and a rule scored on the logs it was built from gets credit for whatever it found there, signal or noise.

The giveaway is a gate that does better on scrambled data than on real data. Shuffle the condition labels so that no skill effect is left, and a gating strategy based on the skill-free score still gains 4 to 7 pp in the reanalysis, against an apparent 2 to 3 pp on the real logs; on held-out runs it shows no statistically significant improvement [s4].

So run that test on your own gate before you believe it. Refitting on shuffled labels takes one permutation of a column you already have, and whatever the gate gains there is the size of your selection bias. Then score it on runs it never saw, and keep the replay number off any slide.

## The average holds up

The part you can lean on is the pooled lift, because a second, unrelated pair of authors gets it too. In Xu and Wu's study, loading skills raises task-mean pass rate by 26.7 to 36.0 points for GPT-5.5 and by 18.0 to 26.0 points for DeepSeek V4-Flash [s6].

The same study also asked whether it matters how abstract a skill's guidance is, and that answer already sits inside the noise: concrete guidance beats abstract guidance by 0.7 points on one model and loses by 6.7 on the other, with both 95% bootstrap intervals crossing zero [s7]. It is the red-rows problem again, in a second paper and on a different axis.

> [!NOTE]
> Neither arm of the SkillsBench comparison was quite what its label says. Four tasks shipped placeholder skill directories, and one execution harness added 48 built-in skills in most runs [s5]. Read any per-task delta from that table with both in mind.

## Before you drop a skill

Here is what I would do with a red row. Pair the runs: same task, same seed budget, same harness, with and without the skill. Judge the skill on the pooled paired difference over the tasks it is meant for, and fix the number of runs before you start, large enough that the smallest difference you would act on would come with an interval that excludes zero. If that number is more than you can afford, you already know the effect you are chasing is smaller than you can measure, which is a fine reason to leave the skill alone.
