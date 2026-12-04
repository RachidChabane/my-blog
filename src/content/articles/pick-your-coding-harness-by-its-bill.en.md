---
translationKey: coding-agent-harness-tax
lang: en
slug: pick-your-coding-harness-by-its-bill
title: Pick your coding harness by its bill
publishDate: 04-12-2026
tags:
- agentic-coding
- evaluation
category: essays
difficulty: 3
sources:
- label: HarnessTax (arXiv 2612.05657)
  url: https://arxiv.org/abs/2612.05657
  date: 03-12-2026
- label: 'imec aistack: Does your harness matter more than your model?'
  url: https://aistack.imec-int.com/blog/harness-cost
  date: 01-09-2026
contentHash: sha256:55b65fdf4d580dca
publishState: published
---


Once the model is fixed, the coding harness you wrap around it barely changes how many tasks get solved, and it can double what you pay. So I would stop shopping for a harness on pass rate and start shopping on cost per resolved task.

The number that made me think so is 2.1x. With Claude Fable 5 on Terminal-Bench 4.0, Claude Code costs 2.1 times what Pi does, and the paper finds no statistically detectable gap in success rate [s1]. The authors call this the harness tax. If two tools solve the same share of tasks, the one that charges double is simply the worse buy, and nothing in the success column would have told you.

imec reports the same shape from its own tests: the harness had less effect on resolution than they expected, among the popular choices, while one resolved task cost either $0.35 or $0.70 depending on the harness and model pairing [s2]. That spread mixes the two variables, so it cannot isolate the harness. I read it as a second group seeing the same order of magnitude, not as a second proof of 2.1x.

## Where the money probably goes

The sharpest case is subagents. Turning them on in Codex raised cost 3.0x on Terminal-Bench 2.0 and bought no improvement in success [s1]. Nobody here breaks that 3.0x into more requests versus fatter requests, but I would bet on both. A subagent starts from a fresh context, so it pays again for a system prompt and a full set of tool definitions before doing any work, and that is exactly the kind of text a provider's prompt cache only discounts when the prefix is byte-identical from one request to the next.

So the questions to ask a harness are boring ones. How many requests does it make per task? How many input tokens go into each? How much of that comes back as cache hits? Does it reorder its tool list between turns? Cost is requests times tokens per request, and a harness can lose on either factor without losing a single task. Log all three on your own workload and compare harnesses on the same model. This is my hypothesis, not a measurement: neither source breaks cost down this way, and I have not run it.

## The objection, and where I stop

The obvious pushback is that these benchmarks are short and well specified, so success saturates and every harness looks the same. On a long, messy task the harness that prunes context aggressively might fail where the expensive one holds on. I cannot rule that out, and neither source tests it. It also changes how you read the metric: cost per resolved task is a fair comparison only while success rates are close, so check that first on your hardest tasks, and let the bill decide only when they are.

The vendor multipliers will age too, since caching rules and prices move. What I expect to last is the arithmetic. Before you adopt a harness, ask what it re-sends on every request, because that is where the 2.1x and the 3.0x come from.
