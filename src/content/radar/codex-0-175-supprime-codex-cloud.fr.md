---
translationKey: codex-cli-0-175-exec-cloud
lang: fr
slug: codex-0-175-supprime-codex-cloud
title: Codex 0.175.0 supprime codex cloud
publishDate: 11-12-2026
kind: tool
tags:
- Codex
- OpenAI
- agents
- CLI
summary: Codex CLI 0.175.0 (9 décembre 2026) déplace les tâches Cloud vers `codex
  exec --cloud` et supprime `codex cloud` et `codex apply`. Les scripts et jobs de
  CI qui les appellent cassent à la mise à jour.
sources:
- label: GitHub release rust-v0.175.0
  url: https://github.com/openai/codex/releases
  date: 09-12-2026
- label: Releasebot - Codex updates by OpenAI
  url: https://releasebot.io/updates/openai/codex
  date: 09-12-2026
contentHash: sha256:49229b7b50a90e9f
publishState: published
---

La suppression de `codex cloud` est la partie facile : `codex exec --cloud` le remplace, sait reprendre un fil Cloud existant et streame les résultats en JSON [s1]. Ce qui m'inquiète, c'est ce qui n'a pas de remplaçant visible, et du coup ce qui casse chez vous sans prévenir.

Rien ne remplace `codex apply`, en tout cas dans ce que j'ai lu. Les notes de version ne désignent qu'une commande de remplacement, `codex exec --cloud` pour les exécutions Cloud non interactives [s1]. Si un de vos jobs applique en local le résultat d'une tâche Cloud, vérifiez cette étape à la main avant de croire la migration terminée. Je n'ai pas lancé la 0.175.0.

La même version déprécie `-c` et `--config` et les limite aux clés de configuration historiques [s1]. Un wrapper qui surcharge un réglage avec `-c` peut continuer à tourner sans que la surcharge fasse ce que vous croyez, et personne ne verra d'erreur. Je le déduis de la dépréciation, je ne l'ai pas vu se produire.

Les versions 0.177.0 et 0.177.1, sorties le 11 décembre, ne reviennent sur rien de tout ça [s2] : la suppression reste en place dans les versions suivantes, et vos jobs cassent toujours. Je n'ai pas lu toutes les pages de versions suivantes, seulement ces deux-là.

Ce que je ferais aujourd'hui : chercher dans vos dépôts et votre CI les anciennes commandes et les surcharges `-c`, figer la version du CLI dans les jobs que vous ne pouvez pas toucher cette semaine, puis migrer le reste. Sans figer, un `latest` en CI donne un build rouge le jour où l'image du runner se rafraîchit.

```sh
grep -rnE "codex (cloud|apply)|codex .* (-c|--config)" .github scripts Makefile
```
