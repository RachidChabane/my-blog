---
translationKey: coding-agent-harness-tax
lang: fr
slug: choisir-son-harnais-de-code-par-sa-facture
title: Choisir son harnais de code par sa facture
publishDate: 04-12-2026
tags:
- agentic-coding
- evaluation
category: essays
difficulty: 3
sources:
- label: HarnessTax (arXiv 2612.05657)
  url: https://arxiv.org/abs/2612.05657
  date: 03-12-2026
- label: 'imec aistack: Does your harness matter more than your model?'
  url: https://aistack.imec-int.com/blog/harness-cost
  date: 01-09-2026
contentHash: sha256:372664576f308225
publishState: published
---


Le modèle étant fixé, le harnais de code qu'on met autour change à peine le nombre de tâches résolues, mais il peut doubler la note. Du coup, j'arrêterais de comparer les harnais sur le taux de réussite et je les comparerais sur le coût par tâche résolue.

Ce qui m'a convaincu, c'est un 2,1. Avec Claude Fable 5 sur Terminal-Bench 4.0, Claude Code coûte 2,1 fois plus cher que Pi, et l'article ne trouve aucun écart de réussite statistiquement détectable [s1]. Ses auteurs appellent ça la taxe du harnais. Si deux outils résolvent la même part des tâches, celui qui facture le double est juste le moins bon achat, et la colonne de réussite ne vous l'aurait jamais dit.

Chez imec, mêmes ordres de grandeur dans leurs propres tests : le harnais a moins pesé sur la résolution qu'ils ne l'attendaient, parmi les choix courants, alors qu'une tâche résolue coûtait 0,35 $ ou 0,70 $ selon le couple harnais et modèle [s2]. Cet écart mélange les deux variables, il n'isole donc pas le harnais. Je le lis comme un second groupe qui voit le même ordre de grandeur, pas comme une deuxième preuve du 2,1.

## Où part l'argent, probablement

Le cas le plus net, ce sont les sous-agents. Les activer dans Codex multiplie le coût par 3,0 sur Terminal-Bench 2.0 sans rien gagner en réussite [s1]. Personne ne décompose ce 3,0 entre plus de requêtes et requêtes plus lourdes, mais je parierais sur les deux. Un sous-agent repart d'un contexte neuf : il repaie un prompt système et toutes les définitions d'outils avant d'avoir fait quoi que ce soit, et c'est précisément le genre de texte que le cache de prompt d'un fournisseur ne rabat que si le préfixe est identique à l'octet près d'une requête à l'autre.

Les questions à poser à un harnais sont donc plutôt ennuyeuses. Combien de requêtes par tâche ? Combien de jetons d'entrée dans chacune ? Quelle part revient en cache ? Réordonne-t-il sa liste d'outils entre deux tours ? Le coût, c'est le nombre de requêtes multiplié par les jetons par requête, et un harnais peut perdre sur l'un des deux facteurs sans rater une seule tâche. Journalisez les trois sur votre charge réelle et comparez les harnais sur le même modèle. C'est une hypothèse de ma part, pas une mesure : aucune des deux sources ne décompose le coût ainsi, et je ne l'ai pas testé.

## L'objection, et où je m'arrête

On répondra que ces benchmarks sont courts et bien spécifiés, donc que la réussite sature et que tous les harnais se ressemblent. Sur une tâche longue et sale, le harnais qui taille fort dans le contexte peut échouer là où le plus cher tient bon. Je ne peux pas l'exclure, et aucune des sources ne le teste. Cela change aussi la lecture de la métrique : le coût par tâche résolue ne se compare honnêtement que si les taux de réussite sont proches. Vérifiez donc d'abord ça sur vos tâches les plus dures, et laissez la facture trancher seulement s'ils le sont.

Les multiplicateurs vieilliront aussi, puisque les règles de cache et les prix bougent. Ce qui devrait tenir, c'est l'arithmétique. Avant d'adopter un harnais, demandez-vous ce qu'il renvoie à chaque requête : c'est de là que viennent le 2,1 et le 3,0.
