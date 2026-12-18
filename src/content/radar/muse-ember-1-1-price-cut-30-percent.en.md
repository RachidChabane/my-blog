---
translationKey: muse-ember-1-1-price-cut
lang: en
slug: muse-ember-1-1-price-cut-30-percent
title: 'Meta ships Muse Ember 1.1: cheaper per token, more hallucinations'
publishDate: 18-12-2026
kind: release
tags:
- Meta
- Muse Ember
- agents
- evals
summary: Meta's Muse Ember 1.1 costs 30% less per token than 1.0 and scores higher
  on independent coding-agent evals. If you run agents on it, the catch is a hallucination
  rate that rose from 17.4% to 24.2%.
sources:
- label: Meta Model API product page
  url: https://dev.meta.ai/products/meta-model-api/
  date: 18-12-2026
- label: 'Artificial Analysis: Muse Ember 1.1 article'
  url: https://artificialanalysis.ai/articles/muse-ember-1-1
  date: 08-12-2026
- label: 'datastudios.org: Muse Ember 1.1 API pricing'
  url: https://www.datastudios.org/post/meta-muse-ember-1-1-api-pricing-0-07-input-0-35-output-30-percent-cheaper
  date: 09-12-2026
contentHash: sha256:c05c8dc07aa1b766
publishState: published
---

Meta released Muse Ember 1.1 on December 8, 2026: $0.07 input and $0.35 output per million tokens, against $0.10 and $0.50 for 1.0 [s1]. Artificial Analysis puts it at 41 on its Intelligence Index, up 5 points, and at 46 on its Coding Agent Index, two ahead of the much pricier Muse Wonder [s2]. Those are max-effort scores, and Meta's own Terminal-Bench figure of 54.0 is vendor-published, so I would not lean on it.

The price cut is smaller than it looks once you count tokens. Ember 1.1 spends about 96k output tokens per task where 1.0 spent 84k [s2], so at the same task mix your bill drops by roughly 20%, not 30%.

The hallucination rate went from 17.4% to 24.2%. The evaluator's explanation is that the model attempts more questions instead of declining [s2]. For an agent that writes code, attempting more is often fine. For anything that answers from knowledge, it means more confident wrong answers, and you will not see it in a coding benchmark.

Ember 1.0 had a $0.30 / $1.50 tier above 200k tokens, and 1.1 shows no such tier [s1]. Either long prompts got cheaper or the page is incomplete. Send one 500k-token request and read the invoice before you trust the 1M window.

The free promotion ended on December 15, so standard rates apply today [s3]. Ember 1.0 is still listed with no deprecation date [s1].

Given the hallucination jump, I would keep 1.0 as the default and shadow 5 to 10% of your agent traffic on muse-ember-1.1 for a week or two, comparing cost per completed task and wrong-answer rate on your own prompts. If the wrong-answer rate holds, switch the coding-agent routes first and leave anything knowledge-heavy where it is.
