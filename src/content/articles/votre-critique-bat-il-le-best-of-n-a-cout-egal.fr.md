---
translationKey: critic-vs-budget-matched-best-of-n
lang: fr
slug: votre-critique-bat-il-le-best-of-n-a-cout-egal
title: Votre critique bat-il le best-of-n à coût égal ?
publishDate: 11-12-2026
tags:
- evaluation
- agentic-coding
category: essays
difficulty: 3
sources:
- label: 'Beyond Passing Tests: Controlled Re-evaluation of Techniques for LLM-Generated
    Code Quality (arXiv)'
  url: https://arxiv.org/abs/2610.38977
  date: 28-10-2026
- label: Engineering Reliable Coding Agents (arXiv)
  url: https://arxiv.org/abs/2608.13867
  date: 14-08-2026
contentHash: sha256:ac5149077381b3e1
publishState: published
---


Avant de fusionner un critique, une boucle de réparation ou un reranker, je veux savoir s'il bat un simple best-of-n au même coût. Une réévaluation contrôlée de 66 techniques d'amélioration de la qualité du code a trouvé qu'une seule bat le best-of-n sur sa cible principale au-delà de l'intervalle de confiance à 95 % [s1]. Les 65 autres, c'est probablement à elles que ressemble votre critique.

## Pourquoi le graphique avant/après surestime l'étape

Pour justifier une telle étape, on montre d'habitude deux barres : le pipeline sans l'étape, le pipeline avec, la seconde plus haute. Or ce graphique mélange deux choses. L'étape apporte une technique, mais aussi de l'inférence en plus : davantage d'appels, davantage de candidats, davantage de chances que l'un d'eux soit bon. Le best-of-n tout simple profite de tout cela gratuitement, sans composant de plus à maintenir.

Du coup, je compare l'étape au best-of-n qui coûte autant, parce qu'un tirage unique est trop facile à battre. L'étude sur 66 techniques pose exactement cette question, et une seule technique passe l'intervalle à 95 % [s1]. Tant que l'étape ne prouve rien d'autre, partez du principe que la barre a monté parce que vous avez payé plus d'échantillons.

Le test est simple à énoncer. Mesurez ce que coûte l'étape par tâche (appels, tokens, temps réel), puis donnez à l'ancien pipeline le même budget en échantillonnage simple, avec le sélecteur qu'il avait déjà.

```sh
# bras A : un seul tirage (ce que compare le graphique avant/après)
# bras B : pipeline + critique        -> coût par tâche = C
# bras C : best-of-n, n choisi pour que le coût par tâche = C
# on garde le critique seulement si B bat C au-delà du bruit, sur les mêmes tâches
```

Si B et C se recouvrent, le critique n'a aucun argument de qualité pour être fusionné.

## Quand le critique apporte de l'information

Un bon critique peut être plus qu'un rééchantillonneur. Une boucle de réparation qui lit la trace d'un test en échec sait quelque chose que le générateur ignorait, et dix tirages de plus ne le lui apprendront pas. La règle vise donc les étapes dont la seule entrée est la sortie du même générateur, jugée par le même genre de modèle. Une étape qui injecte une vérité externe (tests exécutés, validateur de schéma, retrieval, vérificateur de types) se juge sur l'information qu'elle apporte ; le baseline à budget égal y sert de garde-fou, pas d'argument principal.

Il y a un piège de l'autre côté. Le best-of-n a besoin d'un sélecteur, et on n'en a un bon marché que là où un vérificateur existe, c'est-à-dire justement là où les critiques sont le plus légitimes. Sans aucun vérificateur, le baseline se dégrade en vote majoritaire ou en modèle-juge, et on compare deux étapes jugées par un modèle. Je n'ai pas fait cette comparaison sur un vrai pipeline, donc je ne sais pas dire à quelle fréquence ce cas domine en pratique.

Ce résultat vient d'une seule étude, avec ses tâches et sa génération de modèles. Le best-of-n devient plus efficace quand le générateur s'améliore, donc je rejoue la comparaison à chaque changement de générateur.

## Mesurer au bout du pipeline

Un article sur l'ingénierie d'agents de code fiables observe que les améliorations à une couche se propagent souvent mal jusqu'aux résultats de bout en bout [s2]. Une étape peut battre son baseline à budget égal sur sa propre métrique, comme la part des bugs signalés qui étaient réels, et laisser le résultat final où il était. Je note donc la comparaison sur ce qu'on livre, une tâche terminée ou un patch fusionné.

Une étape qui perd là-dessus peut encore gagner sur le coût par bonne réponse ou sur la latence. Donnez ces chiffres.
