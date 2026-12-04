---
translationKey: speedup-prs-one-evidence-bar
lang: fr
slug: meme-niveau-de-preuve-pour-toute-pr-de-performance
title: Le même niveau de preuve pour toute PR de performance
publishDate: 03-12-2026
tags:
- agentic-coding
- qualite
category: essays
difficulty: 3
sources:
- label: 'Below the Stopwatch (Sehgal, Patel, Panahandeh, Ezzati-Jivan): evidence
    in agent performance PRs'
  url: https://arxiv.org/html/2611.31460v1
  date: 23-11-2026
- label: 'How Do Coding Agents Optimize Software and Report Performance Validation?
    (Peng, Calvo, Kalu, Davis): agent vs human PRs'
  url: https://arxiv.org/html/2610.03969v1
  date: 02-10-2026
contentHash: sha256:e8249c4cd1ec88b1
publishState: published
---


Quand on les reconstruit, beaucoup de PR d'optimisation d'agents ne vont pas plus vite, et c'est la meilleure raison de relire toute PR de performance sans regarder son auteur.

Sehgal et al. en ont reconstruit 82, avant et après la modification, avec un agent de build qui n'a jamais vu la description de la PR, puis ont chronométré et tracé les deux versions (compteurs matériels et traces noyau LTTng compris). Résultat, 32 sont plus rapides, 28 ne bougent pas nettement et 22 sont plus lentes. Mergez sur la seule description et vous prenez les 82, les 22 plus lentes comprises. La description ne vous aurait d'ailleurs pas mis la puce à l'oreille. Sur les 1 343 PR de performance d'exécution ouvertes par des agents dans le jeu de données AIDev, point de départ de l'étude, 57,3 % n'apportent qu'un raisonnement ou rien du tout [s1].

## Ce que le chronomètre ne voit pas

Un chronométrage vous dit qu'un programme va plus vite, et c'est à peu près tout. Il ne dit pas si le gain vient bien du mécanisme décrit dans la PR, ni si le programme sort toujours la même chose. L'étude a regardé les deux. Pour chaque PR, elle a cherché le signal qui aurait dû bouger si l'explication donnée était la bonne. Il bouge dans 34 PR, et pour 20 d'entre elles seules les traces noyau le montrent ; 42 PR modifient aussi leur sortie [s2]. Avec le seul chronomètre, ces 42 sorties modifiées passaient inaperçues.

C'est ce dernier chiffre qui m'inquiète le plus, parce qu'il décrit un speed-up payé par un changement de comportement. Imaginons que la description promette de lire le fichier de config une seule fois au démarrage, au lieu de le relire à chaque requête. Le benchmark accélère, et le chiffre est réel. Sauf que l'ancien code relisait peut-être ce fichier exprès, pour qu'une modification soit prise en compte sans redémarrage, et que ce n'est plus le cas. Aucune mesure de temps ne vous le signalera.

## Et les PR écrites par des humains ?

Les mainteneurs filtrent déjà, me direz-vous. Dans un second article, Peng et al. comparent PR d'agents et PR humaines, et celles des agents sont moins souvent mergées, 54,4 % contre 73,3 % [s3]. Pourquoi ne pas simplement réserver aux agents une voie plus stricte ? Parce qu'un taux de merge compte les PR acceptées et ne mesure aucune vitesse. Personne, dans ces deux articles, n'a reconstruit ni chronométré une PR humaine. On ne sait donc pas à quelle fréquence le gain annoncé par un humain s'effondre une fois mesuré.

Ce que Peng et al. ont lu des PR humaines n'a d'ailleurs rien de rassurant. Les humains appuient leur gain sur un benchmark plus souvent que les agents (57,2 % contre 46,1 %), mais l'écart se referme en fin de période d'étude [s3]. Et dans les deux groupes, environ la moitié des PR validées n'affichent aucune métrique de performance chiffrée [s4]. Une voie réservée aux agents laisse passer toutes ces PR humaines comme une lettre à la poste. Une seule exigence pour tout le monde attrape quand même plus de PR d'agents, tout bêtement parce qu'ils arrivent moins souvent avec un benchmark.

## Un seul niveau d'exigence

Voici ce que je demanderais à toute PR de performance, peu importe qui l'a ouverte. Nommer le mécanisme dont dépend le gain. Nommer le signal qui doit bouger si ce mécanisme est réel. Montrer ce signal avant et après. Montrer que la sortie n'a pas changé. Dans une description de PR, ça donne à peu près ceci (je ne l'ai pas encore essayé sur un vrai projet).

```text
## Gain de performance
Mécanisme : lire le fichier de config une fois au démarrage au lieu de le relire à chaque requête
Signal qui doit bouger : appels read() par requête
Avant / après : strace -c -e trace=read ./bench   (collez les deux résumés)
Sortie inchangée : diff <(./old ./fixtures/in) <(./new ./fixtures/in)   (vide)
Mesure de temps : hyperfine './old' './new'   (facultatif, en dernier)
```

La mesure de temps arrive en dernier exprès, parce que c'est le seul signal qui peut bouger pour une mauvaise raison. Le diff de sortie a sa propre ligne parce qu'une PR peut montrer exactement la baisse de syscalls promise et avoir quand même changé ce que fait le programme. Le même modèle vaut pour une promesse sur les compteurs matériels. Si la description annonce moins de cache misses, la ligne du signal devient `perf stat -e cache-misses`, lancé sur les deux builds. Ça coince pour les gains dont le mécanisme ne laisse pas de signal net, par exemple un speed-up censé venir d'un meilleur warm-up du JIT. Pour ceux-là, prenez le diff de sortie et la mesure de temps, et demandez une ligne honnête dans la PR qui dit que le mécanisme n'est pas vérifié.
