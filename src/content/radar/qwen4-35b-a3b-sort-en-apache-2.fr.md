---
translationKey: qwen4-35b-a3b-apache-open-weights
lang: fr
slug: qwen4-35b-a3b-sort-en-apache-2
title: Qwen4-35B-A3B pèse environ 57B sur disque
publishDate: 07-12-2026
kind: release
tags:
- Qwen
- Qwen4
- vLLM
- SGLang
- open-weight
summary: Les poids de Qwen4-35B-A3B font environ 57B sur disque. C'est le premier
  Qwen4 ouvert de Qwen, avec une fenêtre de 1M de tokens et un réglage reasoning_effort.
sources:
- label: 'Hugging Face model card and config.json: Qwen/Qwen4-35B-A3B'
  url: https://huggingface.co/Qwen/Qwen4-35B-A3B
  date: 04-12-2026
- label: 'LetsDataScience: Alibaba Qwen releases open-weight Qwen4-35B-A3B under Apache-2.0'
  url: https://letsdatascience.com/news/alibaba-qwen-releases-open-weight-qwen4-35b-a3b-under-apache-dfa38350
  date: 04-12-2026
contentHash: sha256:e2e98749a9030238
publishState: published
---

L'équipe Qwen d'Alibaba a publié Qwen4-35B-A3B sur Hugging Face le 4 décembre 2026, sous Apache 2.0. C'est le premier Qwen4 à poids ouverts, après Qwen4-Max qui reste hébergé [s2]. Le modèle est un MoE à 256 experts (8 routés et un partagé par token), avec une fenêtre native de 1 048 576 tokens et du texte, de l'image et de la vidéo en entrée [s1].

La fiche annonce 35B dont 3B actifs, plus un embedding n-gram de 20B et 2B pour la prédiction multi-token [s1] : on est donc plutôt autour de 57B de poids sur disque, ce qui explique aussi que la presse et la fiche ne donnent pas la même taille [s2]. La fiche ne dit pas si la table n-gram doit tenir en mémoire GPU, et je ne l'ai pas lancé : vérifiez ce point avant d'acheter quoi que ce soit.

Seules 10 couches sur 40 portent un cache KV, celles en attention complète (une sur quatre), les autres sont du Gated DeltaNet, et ces couches utilisent 2 têtes KV de dimension 256 [s1]. Mon calcul donne environ 21 Go de cache KV en bf16 par séquence au million de tokens. C'est la concurrence qui vous limitera, bien avant la fenêtre. La fiche parle de « Qwen Sparse Attention » alors que config.json écrit full_attention : prenez 21 Go comme un plafond.

Le réglage de réflexion passe par le chat template, et la valeur par défaut est high :

```bash
vllm serve "Qwen/Qwen4-35B-A3B"

curl localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model": "Qwen/Qwen4-35B-A3B",
       "messages": [{"role": "user", "content": "..."}],
       "chat_template_kwargs": {"reasoning_effort": "low"}}'
```

Les valeurs possibles sont xhigh, high, low et off, et `enable_thinking=False` équivaut à off. L'échantillonnage change selon le mode : temperature 1.0 et top_p 0.95 en réflexion, 0.7, 0.80 et presence_penalty 1.5 sans [s1]. Gardez deux profils d'échantillonnage dans votre client, un par mode.

> [!IMPORTANT]
> Les seuls benchmarks sont ceux de Qwen, et le tableau de scores de la fiche est une image. D'après la presse, un effort de raisonnement plus bas peut provoquer plus de nouvelles tentatives sur les tâches agentiques multi-tours [s2]. Avant de passer un agent en `low`, lancez vos propres tâches en `low` et en `high` et comparez le nombre de tentatives.
