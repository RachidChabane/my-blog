---
translationKey: gemini-interactions-system-input
lang: fr
slug: gemini-system-input-regles-en-cours-de-conversation
title: Gemini permet de changer les règles en pleine conversation
publishDate: 09-12-2026
kind: spec-change
tags:
- Gemini
- Interactions API
- prompt caching
- agents
summary: Pour des sessions d'agent longues, changer les règles en cours de route sans
  perdre le cache supprime un vrai coût, mais en v1beta et seulement par ajout.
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
contentHash: sha256:2ea19c629ce9d63d
publishState: published
---

Google permet maintenant de changer les instructions ou les outils d'une session sans perdre le cache de prompt. C'est l'étape `system_input` de l'API Interactions, en preview publique sur `v1beta` : elle ajoute de nouvelles instructions système, ou modifie les outils via `added_tools` et `removed_tools`. Elle est sortie le 3 décembre 2026 et fonctionne avec `gemini-4-carbon`, `gemini-4-neon` et `gemini-4-hydrogen` [s1].

Jusqu'ici, changer le `system_instruction` de haut niveau ou la liste d'outils en cours de session voulait dire repayer tout l'historique. Pensez à un OAuth qui vient de se terminer, avec un outil qui ne doit exister qu'à partir de là.

Tout s'ajoute, et c'est là le piège. Le guide précise que l'instruction de haut niveau et chaque `system_input` précédent restent dans le contexte jusqu'à la fin, et qu'en cas de conflit le modèle favorise le plus récent [s2]. Rien n'est donc jamais retiré. Si le tour 3 disait « réponds en français » et que le tour 9 veut de l'anglais, c'est à vous d'écrire « ignore la règle de langue précédente », et vous comptez sur une préférence, pas sur une suppression. Au bout de quelques dizaines de tours, on empile des surcharges, et ce prompt-là, je n'aimerais pas le déboguer.

> [!IMPORTANT]
> La requête renvoie une erreur HTTP 400 si le `system_input` n'est pas juste avant une étape `user_input`, s'il y en a plus d'un par tour, s'il est seul, ou s'il partage la requête avec une étape `function_result` [s2].

Cette dernière règle, c'est celle que je vérifierais en premier. Un changement de règle déclenché pendant un appel d'outil ne peut pas partir avec le résultat de l'outil : il attend le prochain tour utilisateur, et le modèle suit les anciennes règles d'ici là. Je n'ai pas lancé le truc, donc testez ce chemin avant de vous y fier.

Je m'en servirais quand un changement invalide vraiment un gros cache, et je laisserais le prompt de base pour tout ce qui est stable. Tant que c'est en `v1beta`, je ne le mettrais pas sur un chemin critique.
