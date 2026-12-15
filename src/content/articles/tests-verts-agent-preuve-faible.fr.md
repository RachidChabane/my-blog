---
translationKey: agent-tests-validity-vs-defect-exposure
lang: fr
slug: tests-verts-agent-preuve-faible
title: Les tests verts d'un agent prouvent peu
publishDate: 15-12-2026
tags:
- agentic-coding
- evaluation
- qualite
category: essays
difficulty: 3
sources:
- label: SpecEngineeringBench (arXiv 2611.32973)
  url: https://arxiv.org/abs/2611.32973
  date: 24-11-2026
- label: Beyond Test Presence (arXiv 2607.12068)
  url: https://huggingface.co/papers/2607.12068.md
  date: 13-07-2026
contentHash: sha256:8a328ce9bbded2fa
publishState: published
---


Si votre règle de merge pour les PR d'agent est « des tests ont été ajoutés et la CI est verte », vous validez sur trois signaux que les agents produisent presque par défaut. Dans SpecEngineeringBench, les tests écrits par sept agents de code de pointe passent sur le commit de tête dans 91,47 % des cas et couvrent 80,48 % du code modifié, mais seulement 26,36 % échouent avant le correctif et passent après [s1].

Je pense que les relecteurs lisent les deux premiers chiffres comme une preuve du troisième, alors que l'article lui-même parle de découplage.

## Trois chiffres, un seul compte

Un test « fail-to-pass » échoue sur le code d'avant le correctif et passe sur le code d'après. C'est la définition la plus opérationnelle de « ce test aurait attrapé le bug ». Le vert et la couverture, eux, ne regardent que le code corrigé. Rien dedans ne demande ce que le test fait face au code cassé.

L'écart entre 91,47 % et 26,36 % vient de deux questions différentes, qui reçoivent deux réponses très différentes. Un test peut être valide, passer proprement et exécuter 80 % des lignes modifiées tout en vérifiant quelque chose que l'ancien code buggé satisfaisait déjà.

Le même papier montre où ça se perd. Le rappel de localisation vaut 78,11 % au niveau du fichier et tombe à 51,29 % au niveau de la fonction [s1]. L'agent trouve le plus souvent le bon fichier. Dès qu'on descend à la fonction, il teste volontiers sa voisine plutôt que la fautive. Un outil de couverture compte ça sans broncher : les lignes du diff ont été exécutées, le pourcentage monte, et le test fige un comportement qui n'a jamais été cassé.

Je ne lirais pas « presque aucune information » dans ces chiffres. Une population à 91 % de réussite et 26 % de fail-to-pass peut très bien garder une corrélation entre couverture et fail-to-pass, et il n'y a pas de référence humaine : 26 % est peut-être le score d'un benchmark difficile plus que celui des agents. Ce que les chiffres soutiennent est plus étroit, mais suffit à changer une règle : quand presque tout passe, passer ne sépare plus les bons tests des mauvais, et ne remplace pas la vérification fail-to-pass.

## Des tests qui ont l'air rigoureux, et qui le sont

Un second papier, une analyse statique de tests d'agents et d'humains dans la nature, arrive au même endroit par l'autre côté. Les tests d'agents ont presque deux fois plus de variété dans les vérifications de bornes (0,62 contre 0,32) et testent plus souvent la null-safety (13,40 % contre 8,3 %) [s2]. On ouvre le fichier et ça ressemble à du travail d'ingénieur soigné : entrée vide, None, le off-by-one au bord.

La variété des bornes, c'est la minutie visible qui, je suppose, fait passer une pull request en lecture diagonale. Les humains gardent de leur côté un léger avantage sur la force des assertions : 88,1 % d'assertions fortes contre 85,37 % pour les agents [s2]. Trois points d'écart, c'est peu, mais c'est l'assertion qui décide si le test peut échouer sur l'ancien code.

D'où une règle que j'appliquerais aux tests d'agents en particulier : lisez l'assertion avant de lire les entrées. Douze valeurs limites envoyées dans un `assert result is not None` ont l'air sérieuses et ne détectent rien qu'un crash ne détecterait pas.

## Ce que les deux papiers ne disent pas ensemble

Un papier exécute des tests sur des défauts injectés avec sept agents. L'autre analyse des fichiers de test sans jamais les confronter à un défaut. Aucun ne mesure les marqueurs de minutie et l'exposition aux défauts sur les mêmes tests, donc les rapprocher est mon inférence : les marqueurs que les agents maximisent ne suivent pas l'exposition. Aucun résultat conjoint n'a été mesuré, et la seconde étude précède la première de plusieurs mois, donc les agents ne sont probablement pas de la même génération.

Je trouve quand même l'inférence plus probable que l'inverse. Les deux études s'accordent sur la forme, et le mécanisme est simple : la variété et le taux de réussite coûtent peu, alors que l'exposition demande un modèle du défaut que l'agent n'a souvent pas, ce que suggère la chute au niveau fonction.

## Le test instable qui simule une détection

Le second papier ajoute un coût facile à rater. Les tests d'agents ont un risque d'instabilité plus élevé, avec un taux de candidats de 0,41 contre 0,30, surtout à cause des entrées-sorties fichier et de la logique non déterministe [s2].

L'instabilité (flakiness) est d'habitude rangée dans les agacements de CI. Ici c'est pire : elle corrompt le seul contrôle qui fonctionne. Un gate fail-to-pass lance le nouveau test sur le code d'avant le correctif et attend un échec. Un test qui échoue au hasard y échoue aussi, et le gate lit ça comme une détection. Vous obtenez un gate vert sur un test qui n'aurait pas attrapé le bug, produit par le défaut même qui rend le test peu fiable plus tard. Relancer n'est donc pas un bonus par-dessus le fail-to-pass : sans les relances, le bruit suffit à le tromper.

## Ce que je mettrais comme gate

Ne lancez que les nouveaux tests sur le code d'avant le correctif, plusieurs fois, et exigez le même échec à chaque fois :

```bash
base=$(git merge-base origin/main HEAD)
git worktree add ../prefix "$base"
cp -r tests/new_for_this_pr ../prefix/tests/
cd ../prefix
for i in 1 2 3 4 5; do pytest tests/new_for_this_pr -q || echo "fail $i"; done
```

Cinq, c'est arbitraire. Tout est dans la lecture du résultat. Un test qui échoue cinq fois sur cinq sur l'ancien code, avec le même message d'assertion, et passe cinq fois sur cinq sur le nouveau, détecte vraiment. Un test qui échoue trois fois sur cinq sur l'ancien code est instable, et son fail-to-pass n'est que du bruit. Si les tests de l'agent n'échouent jamais sur l'ancien code, la PR a des tests et aucune preuve.

Le vert et la couverture restent dans la chaîne comme planchers. Un test rouge reste un problème, une ligne modifiée jamais exécutée reste un trou. Ils cessent simplement de compter comme preuve que les tests trouvent des bugs.

On me dira que le gate fail-to-pass est déjà la norme en évaluation façon SWE-bench. Pour les benchmarks, oui ; en revue, « tests ajoutés, CI verte » reste ce sur quoi la plupart des PR d'agent sont mergées.

Je n'ai rien exécuté de tout ça, et si vos agents partent d'une reproduction qui échoue, les 26 % ne s'appliquent peut-être pas à vous. Pour le savoir, passez le gate ci-dessus sur vos vingt dernières PR d'agent et comptez combien de tests échouent sur l'ancien code.
