---
translationKey: glm-5-4-coding-plan-only
lang: fr
slug: glm-5-4-reserve-au-coding-plan
title: GLM-5.4 n'est disponible que via le Coding Plan
publishDate: 04-12-2026
kind: release
tags:
- GLM-5.4
- Z.ai
- Loop Transformer
- coding agents
summary: L'API à l'usage et les poids ouverts n'ont pas encore de date.
sources:
- label: Z.AI developer docs, GLM-5.4 overview
  url: https://docs.z.ai/guides/llm/glm-5.4
  date: 23-11-2026
- label: VKTR, Z.ai's GLM-5.4 Runs Its Layers Twice to Rival 2T-3T-Parameter Models
  url: https://www.vktr.com/ai-platforms/zais-glm54-runs-its-layers-twice-to-rival-2t-3t-parameter-models/
  date: 23-11-2026
contentHash: sha256:09e0adf4e1739a0c
publishState: published
---

Z.ai a sorti GLM-5.4 le 23 novembre 2026, et pour l'instant on ne peut l'appeler que via un abonnement GLM Coding Plan, ZCode ou Z.ai Chat. L'API à l'usage et les poids ouverts sont tous les deux « prévus », sans date ni pour l'un ni pour l'autre [s2]. Je n'ai pas pu récupérer l'annonce d'origine de Z.ai, donc je m'appuie sur la page de doc (non datée) et sur l'article du 23 novembre.

Si votre agent de code parle à un endpoint facturé au token, il n'y a donc rien vers quoi basculer. L'abonnement a ses propres limites de débit et ses propres conditions, et c'est la première chose à lire avant de prévoir une migration.

Ce qui m'intrigue dans ce modèle, c'est qu'il repasse deux fois sur les mêmes 28 couches de la base GLM-5, la seconde passe affinant la première. Ça devrait coûter plus de calcul par token qu'une passe unique. Aucune des deux sources ne donne de latence ni de prix, donc je ne sais pas ce que ça change sur la facture ou sur le temps de réponse. Le contexte monte à 1M, avec jusqu'à 128K en sortie [s1].

Z.ai ne publie pas de score de benchmark pour GLM-5.4 [s2], et la seule figure comparative de la doc porte sur un modèle 30B [s1]. Si quelqu'un vous dit qu'il bat GLM-5.2 ou 5.3 en code, ça ne vient pas du fournisseur. Faites-le tourner sur vos propres tâches de dépôt avec l'abonnement, c'est pour l'instant le seul test qui vaille quelque chose.

Si vous l'essayez, la doc demande des réglages précis [s1] :

```json
{
  "thinking": { "type": "enabled", "clear_thinking": false },
  "temperature": 1,
  "top_p": 0.95,
  "reasoning_effort": "max"
}
```

`thinking.type` n'accepte que `enabled`, donc le raisonnement reste actif même quand vous voudriez économiser des tokens.
