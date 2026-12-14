---
translationKey: gpt-6-3-astra-persistent-reasoning
lang: en
slug: gpt-6-3-astra-can-work-24-hours-on-one-request
title: GPT-6.3 Astra can work on one request for 24 hours
publishDate: 14-12-2026
kind: release
tags:
- OpenAI
- GPT-6.3 Astra
- Responses API
- agents
summary: Persistent reasoning, in beta in the Responses API, swaps reasoning effort
  for a 24-hour deadline. In production, your harness has to handle a tool result
  that arrives too late, or it gets an HTTP 400.
sources:
- label: OpenAI API changelog
  url: https://developers.openai.com/api/docs/changelog
  date: 11-12-2026
- label: 'OpenAI guide: Persistent reasoning'
  url: https://developers.openai.com/api/docs/guides/persistent-reasoning
  date: 11-12-2026
- label: MacRumors launch report
  url: https://www.macrumors.com/2026/12/11/openai-gpt-6-3-astra/
  date: 11-12-2026
- label: 'OpenAI guide: Migrating from GPT-6.2 Astra'
  url: https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra
  date: 11-12-2026
contentHash: sha256:2e84e4c3571761a5
publishState: published
---

OpenAI shipped `gpt-6.3-astra` on 11 December [s1]. To turn persistence on, drop the reasoning effort, set `reasoning.experimental.persistent.deadline` and add the hosted `clock` tool. The only accepted deadline is `"24h"` [s2]. Wanted to give a job one hour? Tough. The docs warn that token usage and cost can go up, and token prices, unchanged from GPT-6.2 Astra at $8 in and $40 out per million [s3], tell you nothing about what one long run will cost.

The part that will bite is the clock itself. Background queue time and time spent waiting on your tools both count. Return a function result after the cutoff and you get an HTTP 400, and putting `"24h"` back in the top-level `reasoning` settings does not renew anything [s2]. Picture a tool that waits for a human approval, requested on Friday evening and granted on Monday. To carry on, send the result and a `configuration_update` item in the same `input` array:

```json
{
  "type": "configuration_update",
  "reasoning": { "experimental": { "persistent": { "deadline": "24h" } } }
}
```

A run that expires between steps comes back `incomplete` with reason `reasoning_deadline_exceeded` [s2]. I found nothing saying whether you get partial output or pay for the work already done.

Keep approval-gated tools out of persistent runs until your harness appends that item on late results. Before any function that changes an external system, write the operation and its `call_id` to durable storage, or a crash leaves you guessing whether it already happened. And if you are on the Conversations API, pass `truncation`, or rely on Responses multi-agent, this mode is not for you yet [s2].

Moving from 6.2 has its own trap, even without persistence. There is no Pro mode and no Ultrafast, and a saved Agents API agent that uses `"ultrafast"` keeps it if you only change the model, so the update fails [s4]. Change `service_tier` in the same request.
