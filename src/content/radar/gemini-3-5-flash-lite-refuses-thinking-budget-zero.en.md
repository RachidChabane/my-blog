---
translationKey: gemini-2-5-flash-reroute-flash-lite-rejects-thinking-budget-zero
lang: en
slug: gemini-3-5-flash-lite-refuses-thinking-budget-zero
title: Gemini 3.5 Flash-Lite refuses thinking_budget 0
publishDate: 01-12-2026
kind: spec-change
tags:
- Gemini
- Gemini API
- pydantic-ai
- migration
summary: If your code turns thinking off on `gemini-2.5-flash` with a budget of 0,
  that request now reaches `gemini-3.5-flash-lite`, a model that has already answered
  it with a 400. On pydantic-ai, remove the setting you added last week to keep that
  0 on your Gemini API calls.
sources:
- label: Google, Gemini API release notes
  url: https://ai.google.dev/gemini-api/docs/changelog
  date: 02-11-2026
- label: pydantic-ai PR 14414, minimum thinking_budget for gemini-2.5-flash ahead
    of its reroute
  url: https://github.com/pydantic/pydantic-ai/pull/14414
  date: 24-11-2026
- label: pydantic-ai v2.75.0 release notes
  url: https://github.com/pydantic/pydantic-ai/releases/tag/v2.75.0
  date: 25-11-2026
- label: CloudInsight, Gemini 2.5 Pro and Flash auto-route from December 1
  url: https://cloudinsight.cc/en/blog/gemini-2-5-pro-flash-migration
  date: 19-11-2026
contentHash: sha256:74c84c9c86a012a9
publishState: published
---

As of 1 December, a Gemini API call that names `gemini-2.5-flash` is answered by `gemini-3.5-flash-lite`, and one that names `gemini-2.5-pro` by `gemini-3.8-flash` [s1]. Of all the requests that change model under you this way, the one I would check first is the request that turns thinking off.

On 2.5 Flash, turning thinking off meant sending a thinking budget of 0. The pydantic-ai maintainers tried that against the target model directly on 24 November and got `400 Request contains an invalid argument.` back, while the same call with a budget of 128 went through with a 200 and no thought tokens [s2]. Their test skipped the router and sent the old request, unchanged, to the new model.

Google's own list of breaking changes has `thinking_level` replacing `thinking_budget` and stops there [s1]. Nothing in it says the old thinking-off request gets refused. I have not run the call, and nothing I read says whether the router rewrites that request on its way to the new model. Until someone shows that it does, I would plan as if it doesn't.

If you use pydantic-ai, the trap is in last week's release. Since v2.75.0, `thinking=False` on `gemini-2.5-flash` through the Gemini API sends a budget of 128 instead of 0, and the release notes offered two ways to keep the 0 until the reroute [s3]. If you took one of them to keep the old behaviour, that line now sends the request that got the 400, on every Gemini API call. Delete it before anything else. This finds both opt-outs, and a hand-written 0 in any spelling:

```sh
grep -rnE "thinking_?[bB]udget['\"]?[[:space:]]*[:=][[:space:]]*0([^0-9]|$)|thinking_always_enabled=False" .
```

The grep cannot tell a Gemini API call from a Vertex AI one, and a Vertex hit stays where it is: the fix keeps 0 on Vertex because Google's notice does not name it [s2]. That also means nobody has said what Vertex will do with a 0 later, so if you turn thinking off there, try the call in staging before you rely on it. As for `gemini-2.5-flash-lite`, it is a different string, outside the reroute [s4].

Once the Gemini API lines are gone, change `gemini-2.5-flash` to `gemini-3.5-flash-lite` yourself; that is the model answering anyway, and your logs and eval runs will then say so. Keep that order, because after the rename any line you missed sends its old request straight to the new model, with no router in between that might have rewritten it. Then re-run the evals you tuned on 2.5 Flash, since a Flash caller is now served by a Lite tier.
