---
translationKey: gpt-6-3-astra-persistent-reasoning
lang: fr
slug: gpt-6-3-astra-peut-travailler-24-heures-sur-une-requete
title: GPT-6.3 Astra peut travailler 24 heures sur une requête
publishDate: 14-12-2026
kind: release
tags:
- OpenAI
- GPT-6.3 Astra
- Responses API
- agents
summary: La persistance, en bêta dans la Responses API, remplace l'effort de raisonnement
  par une échéance de 24 heures. En production, votre harness doit gérer un résultat
  d'outil qui arrive trop tard, sous peine d'une erreur HTTP 400.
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
contentHash: sha256:9d2d5ad95e72bee4
publishState: published
---

OpenAI a sorti `gpt-6.3-astra` le 11 décembre [s1]. Pour activer la persistance, retirez l'effort de raisonnement, fixez `reasoning.experimental.persistent.deadline` et ajoutez l'outil hébergé `clock`. La seule échéance acceptée est `"24h"` [s2]. Vous vouliez accorder une heure à un job ? Raté. La documentation prévient que la consommation de tokens et la facture peuvent grimper, et le prix au token, resté celui de GPT-6.2 Astra (8 dollars en entrée et 40 en sortie par million [s3]), ne dit rien du coût d'un long run.

Le vrai piège, c'est l'horloge. L'attente en file (mode background) compte, l'attente de vos outils aussi. Renvoyez un résultat de fonction après l'échéance et l'API répond HTTP 400. Remettre `"24h"` dans les réglages `reasoning` de la requête ne renouvelle rien [s2]. Pensez à un outil qui attend une validation humaine, demandée le vendredi soir et accordée le lundi. Pour reprendre, envoyez le résultat et un item `configuration_update` dans le même tableau `input` :

```json
{
  "type": "configuration_update",
  "reasoning": { "experimental": { "persistent": { "deadline": "24h" } } }
}
```

Un run qui expire entre deux étapes revient en `incomplete`, avec la raison `reasoning_deadline_exceeded` [s2]. Je n'ai rien trouvé qui dise si vous récupérez une sortie partielle, ni si le travail déjà fait est facturé.

Pas d'outil soumis à validation dans un run persistant tant que votre harness n'ajoute pas cet item aux résultats tardifs. Avant toute fonction qui modifie un système externe, enregistrez l'opération et son `call_id` dans un stockage durable. Sinon, après un crash, vous ne saurez pas si elle a eu lieu. Et si vous utilisez la Conversations API, le paramètre `truncation` ou le multi-agent de la Responses API, ce mode n'est pas encore pour vous [s2].

Un agent enregistré dans l'Agents API en `"ultrafast"` garde ce tier si vous passez de la 6.2 à la 6.3 en ne changeant que le modèle, et la mise à jour échoue, même sans persistance [s4]. La 6.3 n'a ni mode Pro ni Ultrafast : changez `service_tier` dans la même requête.
