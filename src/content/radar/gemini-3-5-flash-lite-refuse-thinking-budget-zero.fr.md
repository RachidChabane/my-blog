---
translationKey: gemini-2-5-flash-reroute-flash-lite-rejects-thinking-budget-zero
lang: fr
slug: gemini-3-5-flash-lite-refuse-thinking-budget-zero
title: Gemini 3.5 Flash-Lite refuse thinking_budget à 0
publishDate: 01-12-2026
kind: spec-change
tags:
- Gemini
- Gemini API
- pydantic-ai
- migration
summary: Si votre code coupe le thinking de `gemini-2.5-flash` avec un budget de 0,
  cette requête part désormais vers `gemini-3.5-flash-lite`, qui l'a déjà refusée
  avec une erreur 400. Avec pydantic-ai, retirez le réglage ajouté la semaine dernière
  pour garder ce 0 sur vos appels Gemini API.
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
contentHash: sha256:9cb331d6938f6edb
publishState: published
---

Sur la Gemini API, les appels à `gemini-2.5-flash` partent depuis le 1er décembre vers `gemini-3.5-flash-lite`, et ceux à `gemini-2.5-pro` vers `gemini-3.8-flash` [s1]. Si je ne devais vérifier qu'une seule des requêtes qui changent ainsi de modèle, ce serait celle qui coupe le thinking.

Sur 2.5 Flash, couper le thinking revenait à envoyer un budget de 0. Les mainteneurs de pydantic-ai ont posé la question directement au modèle cible le 24 novembre : avec 0, il a renvoyé `400 Request contains an invalid argument.`, avec 128 il a répondu en 200, sans aucun token de réflexion [s2]. Leur test court-circuitait le routeur et envoyait l'ancienne requête telle quelle au nouveau modèle.

Et Google, dans tout ça ? Sa liste de breaking changes se contente de dire que `thinking_level` remplace `thinking_budget` [s1]. Je n'ai pas lancé l'appel moi-même, et rien de ce que j'ai lu ne dit si le routeur réécrit la requête sans thinking avant de la transmettre. Tant que personne n'a montré qu'il le fait, je tablerais sur un refus.

Pour qui utilise pydantic-ai, le piège vient de la v2.75.0, sortie la semaine dernière. Quand `thinking=False` vise `gemini-2.5-flash` via la Gemini API, elle envoie désormais un budget de 128 au lieu de 0, et ses notes de version proposaient deux façons de garder le 0 jusqu'à la bascule [s3]. Or si vous avez adopté l'une d'elles pour conserver l'ancien comportement, cette ligne renvoie à chaque appel la requête qui a pris le 400. Supprimez-la aujourd'hui, avant toute autre chose. La commande suivante trouve les deux options, ainsi qu'un 0 écrit à la main, quelle que soit la graphie :

```sh
grep -rnE "thinking_?[bB]udget['\"]?[[:space:]]*[:=][[:space:]]*0([^0-9]|$)|thinking_always_enabled=False" .
```

La commande ne fait pas la différence entre la Gemini API et Vertex AI. Si elle tombe sur une ligne qui sert Vertex, laissez-la : le correctif garde le 0 là-bas, parce que l'avis de Google ne cite pas Vertex [s2]. En revanche, personne n'a dit ce que Vertex fera d'un 0 plus tard, alors si vous y coupez le thinking, essayez l'appel en staging avant de compter dessus. Quant à `gemini-2.5-flash-lite`, c'est un autre nom de modèle, hors de la bascule [s4].

Une fois le ménage fait sur les appels Gemini API, passez vous-même à `gemini-3.5-flash-lite`, le modèle qui répond de toute façon ; vos logs et vos runs d'eval porteront alors le bon nom. Si vous renommez d'abord, une ligne oubliée ne passe plus du tout par le routeur, et sa vieille requête arrive tout droit sur le nouveau modèle, sans personne au milieu pour la réécrire. Reste à relancer les evals calibrées sur 2.5 Flash, puisque le code qui appelait un Flash tombe maintenant sur un Lite.
