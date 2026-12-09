---
translationKey: gemini-interactions-system-input
lang: en
slug: gemini-system-input-mid-conversation-rules
title: Gemini lets you change the rules mid-conversation
publishDate: 09-12-2026
kind: spec-change
tags:
- Gemini
- Interactions API
- prompt caching
- agents
summary: For long agent sessions, Gemini's new mid-conversation rule changes remove
  a real cache cost, but only in v1beta and only by appending.
sources:
- label: Gemini API release notes
  url: https://ai.google.dev/gemini-api/docs/changelog
  date: 03-12-2026
- label: 'Gemini API guide: Mid-conversation system instructions'
  url: https://ai.google.dev/gemini-api/docs/mid-conversation-instructions
  date: 03-12-2026
- label: 'Releasebot: Gemini API updates'
  url: https://releasebot.io/updates/google/gemini-api
  date: 03-12-2026
contentHash: sha256:a0ace9b9b9a2eed2
publishState: published
---

On 3 December 2026 Google added a `system_input` step to the Interactions API, in public preview on `v1beta`. It appends new system instructions, or changes the function tools through `added_tools` and `removed_tools`, without invalidating the prompt cache. It works on `gemini-4-carbon`, `gemini-4-neon` and `gemini-4-hydrogen` [s1].

Until now, changing the top-level `system_instruction` or the tool list in the middle of a session meant paying for the whole history again. Picture an OAuth flow that just completed, with a tool that should only exist from that point on.

Everything is appended, and that is the catch. The guide says the top-level instruction and every earlier `system_input` stay in context for the rest of the conversation, and that on a conflict the model favors the most recent one [s2]. So nothing is ever retracted. If turn 3 said "answer in French" and turn 9 wants English, you have to write "ignore the earlier language rule" yourself, and you are trusting a preference, not a delete. Over a few dozen turns you are building a pile of overrides, which is a prompt I would not want to debug.

> [!IMPORTANT]
> A request returns HTTP 400 if the `system_input` is not directly before a `user_input` step, if there is more than one per turn, if it is alone, or if it shares a request with a `function_result` step [s2].

That last rule is the one I would check first. A rule change triggered inside a tool call cannot go out with the tool result: it waits for the next user turn, and the model acts on the old rules until then. I have not run it, so test that path before you rely on it.

I would use it where a change really invalidates a big cache and keep the base prompt for anything stable. With `v1beta` on the label, I would not put it on a critical path yet.
