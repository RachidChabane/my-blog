---
translationKey: muse-ember-1-1-price-cut
lang: fr
slug: muse-ember-1-1-prix-baisse-30-pourcent
title: Muse Ember 1.1 coûte 30 % de moins chez Meta
publishDate: 18-12-2026
kind: release
tags:
- Meta
- Muse Ember
- agents
- evals
summary: Muse Ember 1.1 de Meta coûte 30 % de moins par token que la 1.0 et fait mieux
  aux évaluations indépendantes d'agents de code. Si vous y faites tourner des agents,
  le hic, c'est un taux d'hallucination passé de 17,4 % à 24,2 %.
sources:
- label: Meta Model API product page
  url: https://dev.meta.ai/products/meta-model-api/
  date: 18-12-2026
- label: 'Artificial Analysis: Muse Ember 1.1 article'
  url: https://artificialanalysis.ai/articles/muse-ember-1-1
  date: 08-12-2026
- label: 'datastudios.org: Muse Ember 1.1 API pricing'
  url: https://www.datastudios.org/post/meta-muse-ember-1-1-api-pricing-0-07-input-0-35-output-30-percent-cheaper
  date: 09-12-2026
contentHash: sha256:8f8c3cd00c956d89
publishState: published
---

Meta a sorti Muse Ember 1.1 le 8 décembre 2026 : 0,07 $ en entrée et 0,35 $ en sortie par million de tokens, contre 0,10 $ et 0,50 $ pour la 1.0 [s1]. Artificial Analysis le place à 41 sur son Intelligence Index, soit 5 points de plus, et à 46 sur son Coding Agent Index, deux points devant Muse Wonder, pourtant bien plus cher [s2]. Ces scores sont en effort max, et le 54,0 sur Terminal-Bench vient de Meta lui-même, je ne m'y fierais pas.

La baisse de prix est moins belle une fois qu'on compte les tokens. Ember 1.1 dépense environ 96k tokens de sortie par tâche, là où la 1.0 en dépensait 84k [s2]. À mix de tâches constant, la facture baisse donc d'environ 20 %, pas de 30 %.

Le taux d'hallucination est passé de 17,4 % à 24,2 %. Selon l'évaluateur, le modèle tente de répondre à plus de questions au lieu de s'abstenir [s2]. Pour un agent de code ça passe souvent, mais dès qu'il répond depuis ses connaissances, on récolte plus de mauvaises réponses données avec aplomb, et un benchmark de code ne les montrera pas.

Ember 1.0 avait un palier à 0,30 $ / 1,50 $ au-delà de 200k tokens, et la 1.1 n'en affiche aucun [s1] : soit les longs prompts sont devenus moins chers, soit la page est incomplète. Envoyez une requête de 500k tokens et lisez la facture avant de faire confiance à la fenêtre de 1M.

La promotion gratuite s'est terminée le 15 décembre, donc les tarifs standard s'appliquent aujourd'hui [s3]. Ember 1.0 reste listé, sans date de dépréciation [s1].

Vu le saut d'hallucinations, je garderais la 1.0 par défaut et j'enverrais 5 à 10 % du trafic de vos agents vers muse-ember-1.1 en parallèle, une semaine ou deux, en comparant le coût par tâche réussie et le taux de mauvaises réponses sur vos propres prompts. Si ce taux tient, basculez d'abord les routes d'agents de code et laissez en place tout ce qui dépend des connaissances.
