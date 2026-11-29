---
translationKey: skillsbench-per-task-skill-gating-is-noise
lang: fr
slug: jugez-vos-skills-d-agent-sur-des-runs-apparies
title: Jugez vos skills d'agent sur des runs appariés
publishDate: 29-11-2026
tags:
- agentic-coding
- evaluation
category: essays
difficulty: 3
sources:
- label: SkillsBench (Li et al.)
  url: https://arxiv.org/abs/2602.12670
  date: 13-02-2026
- label: What Does Skill Lift Actually Measure? (Zhang and Long)
  url: https://arxiv.org/abs/2611.33943
  date: 25-11-2026
- label: Skill Availability and Presentation Granularity (Xu and Wu)
  url: https://arxiv.org/abs/2605.31408
  date: 29-05-2026
- label: SkillsBench (Li et al.), task-level analysis, full text
  url: https://arxiv.org/html/2602.12670v4
  date: 29-11-2026
contentHash: sha256:5eb74df8dc41ce83
publishState: published
---


Retirer une skill d'agent parce qu'elle a perdu sur quelques tâches d'un benchmark, c'est trancher sur un écart qu'une poignée de runs ne permet pas de mesurer.

## Ce qu'une poignée de runs permet de trancher

Vous gérez une bibliothèque de skills pour un agent de code, vous lancez un benchmark, et il vous rend un tableau d'écarts tâche par tâche. Vous le triez. Les lignes rouges en bas deviennent la liste des skills à supprimer. Sur SkillsBench, pourtant, le bilan global est bon : avec les skills sélectionnées, le taux de réussite moyen grimpe de 33,9 % à 50,5 %, soit 16,6 points de plus [s1]. L'œil file quand même vers le bas du tableau, où 13 tâches sur 87 passent dans le négatif quand on charge les skills [s8].

Et on agit bel et bien sur ces lignes. Des travaux récents trient déjà leurs skills sur les gains par tâche [s2]. Zhang et Long, deux chercheurs extérieurs au projet, s'en prennent justement à cette habitude dans une réanalyse mise en ligne cette semaine.

Or la réanalyse découpe ce tableau plus finement, en cellules : une tâche sous une configuration d'agent donnée. Chaque cellule a tourné au plus trois fois par condition. Une fois la correction pour tests multiples appliquée, plus aucune baisse par tâche n'est significative, et 58 % des cellules ne pouvaient de toute façon afficher aucune baisse [s3]. Ce sont les cellules où la tâche échouait déjà à chaque run sans la skill, et on ne descend pas sous zéro. Le rouge que vous voyez vient des cellules restantes, là où un seul run instable suffit à faire basculer l'écart.

Vous me direz que 13 lignes rouges sur 87 [s8], ça veut bien dire quelque chose, et que certaines skills gênent forcément certaines tâches. Peut-être. Avec si peu de runs par cellule, ces lignes ne prouvent rien, ni dans un sens ni dans l'autre. Pour trancher, il faudrait une nouvelle campagne avec assez de runs, où des pertes par tâche résistent à la correction. Le jour où elle sortira, supprimez ces skills sur ces tâches-là, et je retirerai ce billet.

Une douzaine de lignes suffisent pour sentir l'ampleur du problème. Reprenez 87 tâches [s8] et le plafond de trois runs par bras [s3], donnez à chaque tâche la même probabilité de réussite avec ou sans skill, puis comptez les fois où la skill semble nuire :

```python
import random

random.seed(7)
TASKS, RUNS = 87, 3   # nombre de tâches, et plafond de runs par bras du benchmark
P_PASS = 0.5          # même probabilité de réussite avec ou sans la skill

def pass_rate() -> float:
    return sum(random.random() < P_PASS for _ in range(RUNS)) / RUNS

hurt = sum(1 for _ in range(TASKS) if pass_rate() < pass_rate())  # avec skill < sans
print(f"{hurt} tâches sur {TASKS} perdent à cause d'une skill qui ne fait rien")
```

Avec cette seed, il affiche :

```text
29 tâches sur 87 perdent à cause d'une skill qui ne fait rien
```

Par construction, la skill de ce script n'a aucun effet, et elle récolte pourtant plus de lignes rouges que le vrai tableau de SkillsBench [s8]. Jouez sur `P_PASS` et `RUNS`, et regardez avec quelle lenteur ce nombre baisse quand on ajoute des runs.

## Un gating qui gagne aussi sur étiquettes mélangées

Une fois la liste des skills à supprimer établie, l'étape suivante est souvent un gating, c'est-à-dire une règle qui décide tâche par tâche s'il faut charger une skill. La plus évidente se fie au score de l'agent sur la tâche sans la skill. Pour vérifier une telle règle, on rejoue les logs qu'on a déjà sous la main. Sauf qu'une règle notée sur les logs qui ont servi à la construire est récompensée pour tout ce qu'elle y a trouvé, signal comme bruit.

Le signe qui ne trompe pas, c'est un gating qui fait mieux sur des données brouillées que sur les vraies. Mélangez les étiquettes de condition pour effacer tout effet des skills : dans la réanalyse, une stratégie de gating fondée sur le score sans skill gagne encore 4 à 7 points, alors qu'elle n'en gagnait en apparence que 2 à 3 sur les logs réels [s4]. Sur des runs mis de côté, en revanche, on ne mesure plus aucune amélioration significative.

Faites donc ce test sur votre propre gating avant d'y croire. Recalibrez-le sur des étiquettes mélangées, ce qui tient en une permutation d'une colonne que vous avez déjà : ce qu'il gagne alors donne la taille de votre biais de sélection. Puis notez-le sur des runs qu'il n'a jamais vus, et ne mettez le chiffre du replay sur aucune slide.

## Le gain moyen tient

Sur quoi s'appuyer, alors ? Sur le gain agrégé, parce qu'une équipe sans lien avec les auteurs de SkillsBench retrouve le même ordre de grandeur. Dans l'étude de Xu et Wu, les skills font gagner entre 26,7 et 36,0 points de taux de réussite moyen par tâche à GPT-5.5, et entre 18,0 et 26,0 points à DeepSeek V4-Flash [s6].

La même étude s'est aussi demandé si le niveau d'abstraction des consignes d'une skill compte, et là, on tombe déjà dans le bruit. Des consignes concrètes font mieux que des consignes abstraites de 0,7 point sur un modèle et moins bien de 6,7 points sur l'autre, avec des intervalles bootstrap à 95 % qui contiennent zéro tous les deux [s7]. On retrouve le problème des lignes rouges, dans un second article et sur un autre axe.

> [!NOTE]
> Aucun des deux bras de la comparaison SkillsBench ne correspondait tout à fait à son étiquette. Quatre tâches embarquaient des répertoires de skills factices, et un harness d'exécution ajoutait 48 skills intégrées dans la plupart des runs [s5]. Gardez les deux en tête en lisant n'importe quel écart par tâche de ce tableau.

## Avant de retirer une skill

Voici ce que je ferais d'une ligne rouge. Appariez les runs : même tâche, même budget de seeds, même harness, avec et sans la skill. Jugez la skill sur l'écart apparié, agrégé sur toutes les tâches qu'elle vise, et fixez le nombre de runs avant de commencer : assez pour que le plus petit écart qui vous ferait agir sorte avec un intervalle de confiance qui ne contient pas zéro. Si ce nombre dépasse votre budget, vous savez déjà que l'effet que vous cherchez est trop petit pour vos moyens de mesure, et c'est une bonne raison de laisser la skill tranquille.
