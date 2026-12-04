---
translationKey: amazon-ergo-bedrock-us-or-global-routing-self-host-626gb
lang: fr
slug: amazon-ergo-bedrock-aucun-routage-reserve-ue
title: Sur Bedrock, Amazon Ergo n'a aucun routage réservé à l'UE
publishDate: 03-12-2026
kind: release
tags:
- Amazon Ergo
- Amazon Bedrock
- open-weight
- vLLM
summary: Les poids d'Ergo sont publics, mais sur Bedrock aucun des deux profils proposés
  ne garantit qu'une requête reste dans l'UE.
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
contentHash: sha256:13c03699609b29de
publishState: published
---

Amazon Ergo est arrivé sur Bedrock le 1er décembre 2026 sous l'identifiant `amazon.ergo-1.0`, et on ne peut pas le cantonner à une seule région : c'est cross-Region ou rien [s2].

`us.amazon.ergo-1.0` correspond au profil US Geo, `global.amazon.ergo-1.0` au profil Global [s2]. Le premier ne route qu'entre la Virginie du Nord, l'Oregon, la Californie du Nord et l'Ohio, donc les données restent aux États-Unis. Le second peut envoyer une requête vers n'importe quelle région où le modèle est activé, y compris dans l'UE et en Asie-Pacifique, sans que l'annonce dise où elle atterrira [s1]. Si vos contrats ou votre DPA exigent que les données restent en Europe, ni l'un ni l'autre ne fait l'affaire.

Héberger les poids vous-même commence par un achat de matériel, puisque le checkpoint pèse 626 Go en MXFP4 [s4]. La recette vLLM part par défaut sur 4× GB300 NVL4 et sert le modèle depuis une image dédiée, `vllm/vllm-openai:amazon-fmr-ergo`, faute de wheel pip pour l'instant [s5]. Vous voilà à figer un tag de conteneur qui porte le nom du modèle et qu'il faudra quitter dès qu'une version normale de vLLM prendra Ergo en charge (bon courage pour le ticket de mise à jour).

Hébergé ou non, Ergo raisonne à chaque appel, et sa fiche Hugging Face reconnaît que cela consomme plus de tokens de sortie sur les tâches simples [s4]. Or la sortie coûte trois fois plus cher que l'entrée : 3 dollars par million de tokens, contre 1 dollar [s3]. Un appel de classification dont la réponse tient en un mot paie quand même un bloc de raisonnement, au prix fort.

Et non, Ergo n'a pas de niveau `reasoning_effort` à baisser. Sur un SGLang auto-hébergé, le seul levier est de sauter le bloc de raisonnement, requête par requête [s6] :

```python
extra_body={"chat_template_kwargs": {"thinking": False}}
```

Ça vaut pour vos propres serveurs ; je n'ai rien lu qui dise si Bedrock offre le même interrupteur.

Si vos données ont le droit d'aller aux États-Unis, le profil `us.amazon.ergo-1.0` suffit pour un essai, à condition de compter dès le premier jour les tokens de sortie par requête sur votre propre trafic. Sinon, laissez `global.amazon.ergo-1.0` hors de tout service qui les traite.
