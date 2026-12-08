---
translationKey: grader-errors-silently-move-agent-scores
lang: fr
slug: le-correcteur-deplace-un-score-d-agent-sans-trace
title: Le correcteur peut déplacer un score d'agent sans laisser de trace
publishDate: 08-12-2026
tags:
- agents
- evaluation
category: essays
difficulty: 3
sources:
- label: Silent Instrument Errors Reorder Agent Leaderboards (arXiv 2611.04399)
  url: https://arxiv.org/abs/2611.04399
  date: 03-11-2026
- label: 'When Agent Evaluation Becomes Unreliable: oracle failures (arXiv 2610.16067)'
  url: https://arxiv.org/abs/2610.16067
  date: 12-10-2026
contentHash: sha256:099eb9f31c19074b
publishState: published
---


Avant de croire le classement d'un benchmark d'agents public, refaites noter vous-même une partie de ses épisodes : le correcteur est un composant qui peut se tromper sans prévenir personne. Deux preprints récents le documentent, et les écarts ne sont pas minces.

Le premier fait remonter un écart de score jusqu'au correcteur : un contrôle de mode qui lit mal quatre fichiers fait chuter leurs scores de 59 à 82 points, sans afficher la moindre erreur [s1].

## Ce que montrent les deux preprints

Le second s'intéresse aux oracles, ces vérifications qui décident si un épisode est réussi. Sur des tâches de base de données, les réussites tombent de 4 194 à 2 883 sur 4 320 épisodes une fois les échecs d'oracle corrigés [s2]. La correction n'est pas uniforme : elle retire 24 à 34 points par agent et change l'estimation ponctuelle la plus haute. L'agent en tête du tableau n'est donc plus le même quand on répare l'instrument.

Dans les deux cas, le harnais va au bout et un score sort. Ce que vous surveillez sur un run de benchmark (codes de sortie, timeouts, tracebacks) regarde l'agent et le runner, pas l'étape qui transforme un épisode en score. Aucune de ces deux fautes n'aurait été visible dans un run ordinaire.

C'est ce qui me paraît neuf par rapport aux histoires de harnais, qui changent ce que fait l'agent. Ici le comportement est identique et c'est l'enregistrement qui bouge. On peut le tester directement : gardez les épisodes figés, ne changez que le correcteur, et tout mouvement du score vient de l'instrument. Une comparaison de harnais ne permet pas d'isoler ça.

## Ce que je ferais

Mettez le diff avant/après d'une renotation parmi ce que vous demandez en adoptant un benchmark, à côté de la place au classement. Gardez les épisodes bruts, passez une vérification indépendante sur un échantillon, et rapportez de combien les scores bougent.

Ne relancez pas le correcteur seulement sur les épisodes en échec, même si ce sont eux qu'on soupçonne : on trouve les correcteurs trop stricts et on rate les trop laxistes. Un contrôle de mode qui fait échouer à tort un fichier dégonfle un score ; un oracle qui fuit et valide à tort le gonfle, et un audit limité aux échecs n'y regarde jamais. La chute de 4 194 à 2 883 réussites dans l'article sur les oracles [s2] rappelle que cette direction existe. Échantillonnez donc réussites et échecs, et stratifiez par tâche pour qu'une famille de tâches faciles ne domine pas le tirage.

Ensuite, servez-vous du diff comme d'une règle. Si l'écart entre la première et la deuxième place est plus petit que le décalage mesuré à la renotation, déclarez le classement non tranché, et dites-le. Dans le cas des oracles, le décalage suffisait à changer l'estimation du haut du tableau [s2].

## Ce que deux cas ne disent pas

« Vérifiez vos instruments » est un conseil que personne ne conteste, et deux preprints font deux anecdotes. Ils montrent que l'erreur silencieuse de correcteur est possible et jusqu'où elle peut aller ; ils ne disent rien de sa fréquence d'un benchmark à l'autre. Je ne les citerais pas comme un taux de panne, et ce billet ne le fait pas. Une équipe qui pense le bruit du correcteur faible devant les écarts entre agents peut tester cette croyance en un après-midi de renotation.

L'audit n'est pas gratuit, et les articles ne disent pas quelle taille d'échantillon suffit. Si vous ne pouvez pas vous fier au correcteur, il vous faut un second avis, humain ou issu d'un autre vérificateur, et ça coûte. Je n'ai pas lancé ça moi-même et je ne connais pas la bonne taille. Je commencerais petit, stratifié, et je laisserais le premier diff dire s'il faut voir plus grand.
