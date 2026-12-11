---
translationKey: codex-cli-0-175-exec-cloud
lang: en
slug: codex-0-175-removes-codex-cloud
title: Codex CLI 0.175.0 removes codex cloud
publishDate: 11-12-2026
kind: tool
tags:
- Codex
- OpenAI
- agents
- CLI
summary: Codex CLI 0.175.0 (9 December 2026) moves Cloud tasks to `codex exec --cloud`
  and removes `codex cloud` and `codex apply`. Scripts and CI jobs that call them
  break on upgrade.
sources:
- label: GitHub release rust-v0.175.0
  url: https://github.com/openai/codex/releases
  date: 09-12-2026
- label: Releasebot - Codex updates by OpenAI
  url: https://releasebot.io/updates/openai/codex
  date: 09-12-2026
contentHash: sha256:37ae4fdf28af78a7
publishState: published
---

Replacing `codex cloud` is the easy part: `codex exec --cloud` takes over, can resume existing Cloud threads and streams results as JSON [s1]. What worries me is what has no visible replacement, and so what breaks in your setup without telling you.

Nothing replaces `codex apply`, at least in what I read. The notes point non-interactive Cloud runs at `codex exec --cloud` and name no other replacement [s1]. If a job applies a Cloud task's result locally, check that step by hand before you trust the migration. I have not run 0.175.0.

The same release deprecates `-c` and `--config` and limits them to legacy configuration keys [s1]. A wrapper that overrides a setting with `-c` may keep running while the override quietly stops doing what you expect, with no error to see. I am inferring that from the deprecation, I have not watched it happen.

Both 0.177.0 and 0.177.1 landed on 11 December without reverting any of this [s2], so later releases keep the removal and the break stays. I did not read every later release page, only the notes for those two.

What I would do today: search your repos and CI config for the old commands and for `-c` overrides, pin the CLI version in jobs you cannot touch this week, and move the rest. Unpinned, a `latest` in CI turns into a red build on whatever day the runner image refreshes.

```sh
grep -rnE "codex (cloud|apply)|codex .* (-c|--config)" .github scripts Makefile
```
