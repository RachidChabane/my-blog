---
translationKey: glm-5-4-coding-plan-only
lang: en
slug: glm-5-4-coding-plan-only
title: GLM-5.4 is only available through the Coding Plan
publishDate: 04-12-2026
kind: release
tags:
- GLM-5.4
- Z.ai
- Loop Transformer
- coding agents
summary: The pay-as-you-go API and the open weights have no date yet.
sources:
- label: Z.AI developer docs, GLM-5.4 overview
  url: https://docs.z.ai/guides/llm/glm-5.4
  date: 23-11-2026
- label: VKTR, Z.ai's GLM-5.4 Runs Its Layers Twice to Rival 2T-3T-Parameter Models
  url: https://www.vktr.com/ai-platforms/zais-glm54-runs-its-layers-twice-to-rival-2t-3t-parameter-models/
  date: 23-11-2026
contentHash: sha256:a31c35417852150a
publishState: published
---

Z.ai released GLM-5.4 on 23 November 2026, and today the only ways to call it are a GLM Coding Plan subscription, ZCode or Z.ai Chat. The pay-as-you-go API and the open weights are both "planned", with no date for either [s2]. I could not retrieve Z.ai's own announcement, so this rests on the docs page (undated) and the 23 November article.

If your coding agent talks to a metered endpoint, there is nothing to switch to yet. The subscription route has its own rate limits and terms, and those are the first thing to read before planning a migration.

What interests me about this model is that it runs the same 28 layers of the GLM-5 base twice, the second pass refining the first. That should cost more compute per token than a single pass. Neither source gives a latency or price figure, so I don't know what it does to the bill or the response time. The context window is 1M, with up to 128K of output [s1].

Z.ai has published no benchmark scores for GLM-5.4 [s2], and the only comparison figure in the docs is for a 30B model [s1]. If someone tells you it beats GLM-5.2 or 5.3 on code, that did not come from the vendor. Run it against your own repo tasks on the subscription; for now that is the only test worth anything.

If you do try it, the docs ask for a few specific settings [s1]:

```json
{
  "thinking": { "type": "enabled", "clear_thinking": false },
  "temperature": 1,
  "top_p": 0.95,
  "reasoning_effort": "max"
}
```

`thinking.type` only accepts `enabled`, so reasoning stays on even when you would rather save tokens.
