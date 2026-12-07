---
translationKey: qwen4-35b-a3b-apache-open-weights
lang: en
slug: qwen4-35b-a3b-ships-under-apache-2
title: Qwen4-35B-A3B weighs about 57B on disk
publishDate: 07-12-2026
kind: release
tags:
- Qwen
- Qwen4
- vLLM
- SGLang
- open-weight
summary: The weights of Qwen4-35B-A3B come to about 57B on disk. It is Qwen's first
  open Qwen4, with a 1M-token window and a reasoning_effort switch.
sources:
- label: 'Hugging Face model card and config.json: Qwen/Qwen4-35B-A3B'
  url: https://huggingface.co/Qwen/Qwen4-35B-A3B
  date: 04-12-2026
- label: 'LetsDataScience: Alibaba Qwen releases open-weight Qwen4-35B-A3B under Apache-2.0'
  url: https://letsdatascience.com/news/alibaba-qwen-releases-open-weight-qwen4-35b-a3b-under-apache-dfa38350
  date: 04-12-2026
contentHash: sha256:3c37f69f7523864a
publishState: published
---

Alibaba's Qwen team put Qwen4-35B-A3B on Hugging Face on 4 December 2026 under Apache 2.0, the first open-weight Qwen4 after the hosted-only Qwen4-Max [s2]. It is a 256-expert MoE (8 routed experts plus one shared per token) with a native 1,048,576-token window and text, image and video input [s1].

The card says 35B with 3B activated, plus a 20B n-gram embedding and 2B for multi-token prediction [s1], so you are looking at roughly 57B of weights on disk. That is also why coverage and card disagree on the size [s2]. The card does not say whether the n-gram table has to live in GPU memory, and I have not run it, so find that out before you order anything.

Only 10 of the 40 layers are full attention (every fourth one), the rest are Gated DeltaNet, and those full layers use 2 KV heads of dimension 256 [s1]. My arithmetic gives about 21 GB of bf16 KV cache per sequence at the full million tokens. Concurrency will bound you long before the window does. The card calls those layers "Qwen Sparse Attention" while config.json says full_attention, so treat 21 GB as a ceiling.

The thinking switch is a chat template argument, and the default is high:

```bash
vllm serve "Qwen/Qwen4-35B-A3B"

curl localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model": "Qwen/Qwen4-35B-A3B",
       "messages": [{"role": "user", "content": "..."}],
       "chat_template_kwargs": {"reasoning_effort": "low"}}'
```

The accepted values are xhigh, high, low and off, and `enable_thinking=False` is the same as off. Sampling differs per mode: thinking wants temperature 1.0 and top_p 0.95, non-thinking wants 0.7, 0.80 and a presence_penalty of 1.5 [s1]. Keep two sampling profiles in your client, one per mode.

> [!IMPORTANT]
> The only benchmark numbers are Qwen's own, and the score table on the card is an image. Coverage warns that lower reasoning effort may cause more retries in multi-turn agentic tasks [s2]. Before you move an agent to `low`, run your own tasks at `low` and `high` and compare the retry counts.
