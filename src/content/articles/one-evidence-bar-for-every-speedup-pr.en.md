---
translationKey: speedup-prs-one-evidence-bar
lang: en
slug: one-evidence-bar-for-every-speedup-pr
title: One evidence bar for every speedup PR
publishDate: 03-12-2026
tags:
- agentic-coding
- qualite
category: essays
difficulty: 3
sources:
- label: 'Below the Stopwatch (Sehgal, Patel, Panahandeh, Ezzati-Jivan): evidence
    in agent performance PRs'
  url: https://arxiv.org/html/2611.31460v1
  date: 23-11-2026
- label: 'How Do Coding Agents Optimize Software and Report Performance Validation?
    (Peng, Calvo, Kalu, Davis): agent vs human PRs'
  url: https://arxiv.org/html/2610.03969v1
  date: 02-10-2026
contentHash: sha256:72b7fca9da656792
publishState: published
---


Agent speedup PRs often fall apart when someone rebuilds them, and that is the best argument for reviewing every performance PR without asking who wrote it.

Sehgal et al. took 82 of these PRs and had a build agent rebuild each one before and after the change, without ever showing it the claim, then timed and traced both builds: 32 ran faster, 28 showed no clear change and 22 ran slower. The descriptions would not have warned you. Of the 1,343 agent performance PRs in the AIDev dataset that the study started from, 57.3% offered only reasoning or nothing at all [s1]. Merge on the description alone and you take all 82, the 22 slower ones included.

## A stopwatch cannot tell you why

A timing can tell you a run got faster and little else. It can't confirm that the mechanism in the description is what did it, and it has nothing to say about whether the program still prints the same thing. The rebuilt PRs hit both gaps: the signal their stated reason predicts moved in 34 of them, in 20 of those only the kernel traces caught it, and 42 PRs also changed their output [s2].

That last number is a failure mode of its own, and the one that worries me more: a speed-up bought with changed behaviour. Say the description promises that the config file is now read once at startup instead of on every request. The benchmark gets faster, and the number is real. But maybe the old code reread that file on purpose, so that an edit took effect without a restart, and now it doesn't. No timing run will ever mention it.

## The human column

Maintainers do filter already. In a second paper, Peng et al. compare agent and human performance PRs, and the agent ones get merged less often, 54.4% against 73.3% [s3]. So why not just give agent PRs a stricter lane and leave the human ones alone? Because a merge rate counts what got accepted and measures no speed. Nobody in either paper rebuilt or timed a human PR, so how often a human speed-up falls apart is unknown.

What Peng et al. did read of the human PRs is not reassuring. Humans back their claims with a benchmark more often than agents do (57.2% against 46.1%), a gap that closes by the end of the study period [s3]. And across both groups, about half of the validated PRs carry no quantitative performance metric at all [s4]. An author-keyed lane waves every one of those human PRs through, while a single bar still catches more agent PRs, simply because agents show up with a benchmark less often.

## One bar for every performance PR

Here is the bar as I would write it into a PR description (I haven't tried it on a real project yet).

```text
## Performance claim
Mechanism: read the config file once at startup instead of on every request
Signal that must move: read() syscalls per request
Before / after: strace -c -e trace=read ./bench   (paste both summaries)
Output unchanged: diff <(./old ./fixtures/in) <(./new ./fixtures/in)   (empty)
Timing: hyperfine './old' './new'   (optional, last)
```

Timing goes last on purpose, because it is the one signal that can move for the wrong reason. The output diff gets a line of its own because a PR can show exactly the syscall drop it promised and still have changed what the program does. The same template covers a hardware-counter claim: if the description promises fewer cache misses, the signal line becomes `perf stat -e cache-misses`, run against both builds. Where it breaks is a claim whose mechanism leaves no clean signal, say a speed-up that is supposed to come from better JIT warm-up. For those, take the output diff and the timing, and ask for one honest line in the PR saying the mechanism is unverified.
