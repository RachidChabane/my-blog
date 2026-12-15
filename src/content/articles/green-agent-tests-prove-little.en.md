---
translationKey: agent-tests-validity-vs-defect-exposure
lang: en
slug: green-agent-tests-prove-little
title: Green agent tests prove little
publishDate: 15-12-2026
tags:
- agentic-coding
- evaluation
- qualite
category: essays
difficulty: 3
sources:
- label: SpecEngineeringBench (arXiv 2611.32973)
  url: https://arxiv.org/abs/2611.32973
  date: 24-11-2026
- label: Beyond Test Presence (arXiv 2607.12068)
  url: https://huggingface.co/papers/2607.12068.md
  date: 13-07-2026
contentHash: sha256:789e17892aa46258
publishState: published
---


If your merge rule for agent PRs is "tests were added and CI is green", you are gating on the three things agents are best at faking by accident. In SpecEngineeringBench, tests written by seven frontier coding agents pass on the head commit 91.47% of the time and cover 80.48% of the changed code, yet only 26.36% fail before the fix and pass after it [s1].

I think reviewers read the first two numbers as evidence of the third, and the benchmark's own summary says they decouple.

## Three numbers, one of which matters

A fail-to-pass test is a test that fails on the code before the fix and passes on the code after it. It is the closest thing to an operational definition of "this test would have caught the bug". Green and coverage are both properties of the test against the fixed code only. Nothing in them asks what the test does against the broken code.

The gap between 91.47% and 26.36% comes from asking two different questions. A test can be valid, run clean and execute 80% of the changed lines while asserting something the old, buggy code also satisfied.

The same paper shows where the miss happens. Localization recall is 78.11% at file level and drops to 51.29% at function level [s1]. The agent usually finds the right file. Zoom in to the function and it often tests a neighbour of the defective one. A coverage tool will happily count that: the diff lines in the file were executed, the number goes up, and the test pins down behaviour that was never broken.

I would not read "almost no information" into these figures. A population at 91% pass and 26% fail-to-pass can still have coverage that correlates with fail-to-pass inside it, and the paper gives no human baseline, so 26% may be a property of a hard benchmark rather than of agents. What the numbers do support is narrower and still enough to change a policy: when almost everything passes, passing cannot separate the good tests from the bad ones, and it cannot stand in for the fail-to-pass check.

## Boundary checks and assertion strength

A second paper, a static analysis of agent and human tests in the wild, points the same way from the other side. Agent tests carry almost twice the variety of boundary checks (a score of 0.62 against 0.32) and more null-safety testing (13.40% against 8.3%) [s2]. Open one of those files and it reads like a careful engineer wrote it: empty input, None, the off-by-one at the edge.

My guess is that variety of boundary checks is the sort of visible thoroughness that gets a pull request waved through. Humans in the same study kept a small edge on assertion strength, with 88.1% strong assertions against 85.37% for agents [s2]. A gap of under three points is small, but the assertion is what decides whether the test can fail on the old code.

Hence a rule I would apply to agent tests specifically: read the assertion before you read the inputs. A dozen boundary values fed into `assert result is not None` look rigorous and detect nothing that a crash would not.

Putting the two papers side by side is my inference. One executes tests against seeded defects, the other never runs the tests it analyses, and neither measures thoroughness markers and defect exposure on the same tests. The static study also predates the first by months, so the agents are probably not the same generation. I still find it more likely than not: variety and pass rates are cheap to produce, and exposure needs a model of the defect that the agent often does not have, as the function-level drop suggests.

## The flaky test that fakes a detection

The second paper adds a cost that is easy to miss. Agent tests carry a higher flakiness risk, a candidate rate of 0.41 against 0.30, driven mostly by file I/O and non-deterministic logic [s2].

Flakiness is usually filed under CI annoyance. Here it is worse, because it corrupts the one check that works. A fail-to-pass gate runs the new test against the pre-fix code and expects a failure. A test that fails at random fails there too, and the gate reads it as a detection. You get a green gate on a test that would not have caught the bug, produced by the same failure mode that makes the test unreliable later. The flakiness rerun is not a nice extra on top of fail-to-pass; without it fail-to-pass can be gamed by noise.

## What I would gate on

Run only the new tests against the code before the fix, several times, and require the same failure each time:

```bash
base=$(git merge-base origin/main HEAD)
git worktree add ../prefix "$base"
cp -r tests/new_for_this_pr ../prefix/tests/
cd ../prefix
for i in 1 2 3 4 5; do pytest tests/new_for_this_pr -q || echo "fail $i"; done
```

Five is arbitrary. What matters is the reading of the output. Five failures out of five on the old code with the same assertion message, and five passes out of five on the new code, is a detection; three failures out of five is a flaky test, and its fail-to-pass result is noise. If the agent's tests do not fail on the old code at all, the PR has tests and no evidence.

Green and coverage stay in the pipeline as floors. A red test is still a problem and a changed line nobody executes is still a gap. They just stop counting as evidence that the tests find bugs.

Fail-to-pass gating is already standard in SWE-bench-style evaluation, but in review "tests added, CI green" is still what most agent PRs get merged on.

I have run none of this, and if your agents start from a failing reproduction, the 26% may not apply to you. To find out, run the gate above on your last twenty agent PRs and count how many tests fail on the old code.
