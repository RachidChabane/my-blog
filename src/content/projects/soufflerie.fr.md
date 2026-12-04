---
translationKey: 'soufflerie'
lang: 'fr'
slug: 'soufflerie-fr'
name: 'Soufflerie : une soufflerie d''utilisateurs synthétiques pour les produits web'
summary: 'Une soufflerie pour les produits web : une population d''utilisateurs synthétiques qui utilisent un produit comme le feraient des nouveaux venus, dans un vrai navigateur et sur plusieurs jours, avant l''arrivée des vrais. Soufflerie est un nom de code.'
stack:
  - 'Synthetic users'
  - 'Real browser'
  - 'LLM'
  - 'CLI'
  - 'CI gate'
status: 'actif'
links: []
publishState: 'published'
year: '2026'
highlights:
  - 'Chaque personne synthétique ne connaît que l''accroche qui l''a amenée et sa propre situation. Personne ne lui dit où cliquer, et elle agit sur ce qu''un vrai navigateur lui montre à la taille de son écran'
  - 'Les personnes sont tirées dans une population décrite : métier, âge, appareil, qualité du réseau, aisance avec la technologie, handicaps, temps disponible. Le même tirage peut être rejoué'
  - 'La patience est un budget que l''attente, les erreurs et la confusion consomment. Quand il est épuisé, la personne ferme l''onglet, quoi que veuille faire le modèle qui la pilote'
  - 'Le moteur applique lui-même le réseau lent, l''écran et le clavier tactile du téléphone, et le temps de lecture d''un lecteur lent'
  - 'Une étude dure plusieurs jours. Entre deux visites, les personnes oublient une partie de ce qu''elles ont appris, et au retour l''outil mesure le temps qu''elles mettent à retrouver leurs repères'
  - 'Ce qu''une personne dit à un ami après sa visite est tout ce que la cohorte suivante sait du produit. Un groupe de comparaison arrive sans cela'
  - 'Les problèmes sortent classés selon qui ils touchent et à quelle fréquence, en comptes, chacun appuyé par des sessions rejouables pas à pas. Les taux n''apparaissent qu''après calibration sur les données d''usage réelles du produit'
  - 'Les limites sont appliquées sur le réseau : le site du produit, les pages autorisées, les actions interdites bloquées, les actions coûteuses plafonnées, un budget qui arrête la dépense, et une preuve de propriété avant tout test'
  - 'Premier vrai essai sur le produit fictif Notely, personas joués par un vrai modèle : 0 sur 16 est entrée avec la première accroche, 6 sur 16 avec l''accroche réécrite, et 0 de ces 6 n''a obtenu ce qu''elle venait chercher'
metrics:
  - value: '16'
    label: 'personnes synthétiques dans le premier vrai essai'
  - value: '6'
    label: 'sont entrées une fois l''accroche réécrite, 0 avant'
  - value: '5'
    label: 'constats qu''aucun test écrit à l''avance ne cherchait'
architecture:
  caption: 'D''une population décrite à un registre de décisions'
  layers:
    - label: 'Opérateur'
      nodes:
        - 'cockpit'
        - 'ligne de commande'
        - 'porte de CI'
    - label: 'Plan de contrôle'
      nodes:
        - 'planification de l''étude'
    - label: 'Runners'
      nodes:
        - 'navigateur'
        - 'modèle'
        - 'machine de l''utilisateur ou cloud'
    - label: 'Limites réseau'
      nodes:
        - 'pages autorisées'
        - 'actions bloquées'
        - 'actions plafonnées'
        - 'budget de dépense'
        - 'preuve de propriété'
    - label: 'Points d''extension'
      nodes:
        - 'modèles'
        - 'navigateurs'
        - 'méthodes d''accès'
        - 'connecteurs de données'
        - 'outils de tickets'
    - label: 'Résultats'
      nodes:
        - 'constats classés'
        - 'sessions rejouables'
        - 'segments'
        - 'registre de décisions'
gallery:
  - src: '/work/soufflerie/live.png'
    alt: 'La page Live tunnel du cockpit sur des données d''exemple fictives : douze personas utilisent le produit fictif Notely, chaque carte indiquant le métier et l''appareil de la personne, ce qu''elle vient de dire et une barre de patience'
    caption: 'Live tunnel : douze personnes synthétiques sur le produit fictif Notely, avec ce que chacune dit et la patience qui lui reste (données d''exemple)'
  - src: '/work/soufflerie/replay.png'
    alt: 'Le replay d''une session sur des données d''exemple fictives : un cadre de téléphone montrant la page d''accueil de Notely, une barre de patience, et une chronologie de neuf étapes, de l''ouverture de la page d''accueil à l''abandon pendant l''inscription'
    caption: 'Replay : une session pas à pas, avec ce que la personne a vu à la taille de son écran et ce qu''elle a dit (données d''exemple)'
  - src: '/work/soufflerie/findings.png'
    alt: 'La page Findings sur des données d''exemple fictives : un tableau de problèmes avec la page concernée, qui est touché, la fréquence en comptes comme 11 sur 14, et une gravité'
    caption: 'Findings : les problèmes classés selon qui ils touchent et à quelle fréquence, en comptes, chacun avec une session à regarder (données d''exemple)'
---

Soufflerie est un nom de code. Cette page est datée du 5 décembre 2026, et à cette date le logiciel existe et tourne. Les fabriques logicielles livrent désormais des fonctionnalités plus vite que personne ne peut vérifier si de vraies personnes arrivent à s'en servir. Les tests disent que le code marche. Ils ne disent pas qu'une personne comprend la page, trouve le bouton ou revient la semaine suivante. Soufflerie place une population d'utilisateurs synthétiques devant un produit web avant l'arrivée des vrais.

Chaque personne synthétique ne sait que ce que saurait un vrai nouveau venu : l'accroche qui l'a amenée, une ligne de publicité ou la phrase d'un ami, et sa propre situation. Personne ne lui dit où cliquer. Elle voit le produit dans un vrai navigateur, à la taille de son écran, et agit sur ce qu'elle voit. Les personnes sont tirées dans une population décrite, par métier, âge, appareil, qualité du réseau, aisance avec la technologie, handicaps comme la basse vision ou la navigation au clavier seul, et temps disponible, et le même tirage peut être rejoué. Chaque personne a une patience que l'attente, les erreurs et la confusion consomment. Quand elle est épuisée, la personne ferme l'onglet, quoi que veuille faire le modèle qui la pilote. Beaucoup n'entrent jamais parce que l'accroche ne leur parle pas, et c'est aussi un résultat. Le moteur applique lui-même les contraintes mécaniques : un réseau lent est lent, un téléphone a un écran de téléphone et un clavier tactile, un lecteur lent prend le temps de lire.

Une étude dure plusieurs jours. Entre deux visites, les personnes oublient une partie de ce qu'elles ont appris, peuvent recevoir les e-mails du produit et décident de revenir ou non, et au retour l'outil mesure le temps qu'elles mettent à retrouver leurs repères. Ce qu'une personne dit à un ami après sa visite devient la seule chose que la cohorte suivante sait du produit, tandis qu'un groupe de comparaison arrive sans cela.

Une étude produit des problèmes classés selon qui ils touchent et à quelle fréquence, chacun appuyé par des sessions rejouables pas à pas avec ce que la personne a vu, pensé et dit. Elle montre aussi qui est resté et qui est parti, par segment, et tient un registre de décisions : quoi corriger, quoi garder, quoi revérifier. Une release peut être conditionnée à une étude. Les résultats sont des comptes et des rangs. Les taux n'apparaissent qu'une fois la population synthétique calibrée sur les données d'usage réelles du produit.

Les limites sont posées sur le réseau, là où un modèle ne peut pas argumenter : une étude reste sur le site du produit, sur les pages autorisées, avec les actions interdites comme supprimer ou payer bloquées, les actions coûteuses plafonnées, et un budget qui arrête la dépense. Un site ne peut être testé que par quelqu'un qui a prouvé qu'il en est propriétaire, et les visiteurs synthétiques s'identifient.

Soufflerie se compose d'un plan de contrôle qui planifie l'étude, de runners qui jouent les visites avec un navigateur et un modèle sur la machine de l'utilisateur ou dans le cloud, d'un cockpit pour configurer les études et lire les résultats, d'une ligne de commande et d'une porte de CI, et de points d'extension pour les modèles, les navigateurs, les méthodes d'accès, les connecteurs de données et les outils de tickets.

Le premier vrai essai a porté sur Notely, un produit fictif de prise de notes, avec des personas joués par un vrai modèle. Seize personnes ont reçu l'accroche « Ask your notes anything », et 0 sur 16 est allée voir. Avec l'accroche réécrite pour les étudiants, 6 sur 16 sont entrées, et 0 de ces 6 n'a obtenu ce qu'elle venait chercher. Cinq constats en sont sortis, dont une réponse qui ne faisait que répéter la question, et un bouton « Delete my notes » placé à côté de « Ask » qui a fait hésiter quatre des six. Aucun test écrit à l'avance ne cherchait cela. Les captures d'écran de cette page montrent le cockpit sur des données d'exemple distinctes et fictives.
