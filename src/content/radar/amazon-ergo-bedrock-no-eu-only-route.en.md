---
translationKey: amazon-ergo-bedrock-us-or-global-routing-self-host-626gb
lang: en
slug: amazon-ergo-bedrock-no-eu-only-route
title: Amazon Ergo on Bedrock has no EU-only route
publishDate: 03-12-2026
kind: release
tags:
- Amazon Ergo
- Amazon Bedrock
- open-weight
- vLLM
summary: Ergo's weights are open, but neither of the two Bedrock profiles you can
  call it through promises to keep a request in the EU.
sources:
- label: AWS What's New, Amazon Ergo is now available on Amazon Bedrock
  url: https://aws.amazon.com/about-aws/whats-new/2026/11/amazon-ergo-open-weight-foundation-model-amazon-bedrock/
  date: 01-12-2026
- label: Amazon Bedrock User Guide, Amazon Ergo-1.0 model card
  url: https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-ergo-1-0.html
  date: 01-12-2026
- label: Amazon, Introducing Amazon Ergo
  url: https://www.aboutamazon.com/amazon-ergo
  date: 01-12-2026
- label: Amazon FMR, Ergo model card on Hugging Face
  url: https://huggingface.co/Amazon-FMR/Ergo/raw/main/README.md
  date: 01-12-2026
- label: vLLM Recipes, Ergo on vLLM
  url: https://recipes.vllm.ai/Amazon-FMR/Ergo
  date: 01-12-2026
- label: SGLang cookbook, Amazon Ergo
  url: https://docs.sglang.io/cookbook/autoregressive/Amazon/Ergo
  date: 01-12-2026
contentHash: sha256:7253357ffa1f5a6d
publishState: published
---

Amazon Ergo arrived on Bedrock on 1 December 2026 as `amazon.ergo-1.0`, and you cannot pin it to a single Region: it is cross-Region inference or nothing [s2].

`us.amazon.ergo-1.0` is the US Geo profile and `global.amazon.ergo-1.0` the Global one [s2]. The US profile routes only among N. Virginia, Oregon, N. California and Ohio, which keeps the data in the US. The Global profile can route a request to any Region where the model is enabled, EU and Asia Pacific included, and the announcement makes no promise about where a given request lands [s1]. If your contracts or your DPA say the data stays in Europe, neither one will do.

Hosting the open weights yourself starts with a hardware purchase, since the checkpoint is 626 GB in MXFP4 [s4]. The vLLM recipe defaults to 4× GB300 NVL4 and serves from a dedicated image, `vllm/vllm-openai:amazon-fmr-ergo`, because there is no pip wheel yet [s5]. You end up pinning a container tag named after the model, which you will have to move off once a regular vLLM release supports Ergo (enjoy that upgrade ticket).

However you run it, Ergo reasons on every call, and its model card concedes that this burns more output tokens on simple tasks [s4]. Output is the expensive side: $3 per million tokens, against $1 for input [s3]. A classification call whose answer is one word still pays for a reasoning block first, at the higher rate.

And no, Ergo has no `reasoning_effort` tier to turn down. On self-hosted SGLang, the one lever is skipping the reasoning block on a given request [s6]:

```python
extra_body={"chat_template_kwargs": {"thinking": False}}
```

That is for your own servers; nothing I read says whether Bedrock offers the same switch.

If the data may go to the US, `us.amazon.ergo-1.0` is enough for a trial, as long as you count output tokens per request on your own traffic from the first day. If it may not, leave `global.amazon.ergo-1.0` out of any service that handles it.
