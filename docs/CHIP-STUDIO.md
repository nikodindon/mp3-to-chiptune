# CHIP Studio — concevoir une partition que l’on peut jouer

[Accueil](../README.md) · [Feuille de route](../ROADMAP.md)

**Statut — proposition de conception.** Le prototype 0.5 permet de mixer les pistes prérendues dans le navigateur. Ce document décrit le logiciel que nous voulons en tirer. CHIP Studio et CHIP Tiny sont deux usages d’un même projet. Les noms, l’architecture interne et les budgets restent ouverts aux essais.

## Une séance complète

1. **Importer.** Ouvrir un MP3, des WAV séparés ou une partition CHIP. Afficher les étapes d’analyse, leur durée, les modèles choisis et l’espace disque occupé. Reprendre une analyse depuis son dernier résultat valide.
2. **Comparer.** Sélectionner une phrase. Basculer au même instant entre le mix original, une piste isolée et sa reconstruction. Marquer une note douteuse sans interrompre la lecture.
3. **Corriger.** Suivre le curseur commun dans la tablature, le piano roll et la grille de batterie. Changer une note, déplacer une attaque ou choisir un autre doigté. Écouter la boucle avant et après correction.
4. **Réinterpréter.** Remplacer un instrument ou un ampli, ajuster la chaîne d’effets et enregistrer ses gestes de mixage. Conserver plusieurs versions d’une chanson sans refaire la séparation.
5. **Emporter.** Enregistrer la session éditable, exporter un mix ou produire une partition miniature avec un rapport des octets et des détails sacrifiés.

## Le poste de travail

Une interface de séquenceur inspirée des trackers Amiga et des studios MIDI des années 90. Les numéros de mesure, les noms des notes et les raccourcis clavier restent visibles. La couleur complète les libellés. La lecture est utilisable avec la souris, le clavier et, à terme, un contrôleur MIDI.

| Zone | Contenu et gestes |
| --- | --- |
| Transport | Lecture, pause, retour, position en temps et mesures, boucle A/B, vitesse, tempo, tonalité, transposition et métronome |
| Arrangement | Quatre pistes initiales, formes d’onde facultatives, repères intro/couplet/refrain/pont, zoom, curseur et sélection communs |
| Éditeur | Piano roll, tablature défilante, manche, grille de batterie ou syllabes. Hauteur, vélocité, durée, microtiming et courbes d’expression |
| Console | Gain, panoramique, mute, solo, niveaux crête, égaliseur, départs d’effets, bus et marge avant saturation |
| Instrument | Sélecteur de moteur, banque, accordage, articulations, ampli, pédales réordonnables, désactivation individuelle et globale |
| Comparaison | Original, piste Demucs, rendu, deux instantanés de mix. Écoute à niveaux rapprochés et sans déplacement du curseur |
| Inspecteur Tiny | Taille par piste et par famille de données, budget, qualité, temps de génération et écoute des différences |

### Ce qui doit changer pendant la lecture

| Action | Comportement attendu |
| --- | --- |
| Bouger un fader ou ouvrir un filtre | Lisser le changement sur quelques millisecondes pour éviter les clics |
| Passer du clair au saturé | Préparer la nouvelle chaîne puis effectuer un fondu court en gardant la position |
| Remplacer une banque ou un chanteur | Continuer à jouer l’ancienne version pendant le chargement, signaler l’attente et basculer une fois le remplacement prêt |
| Modifier une note déjà jouée | Entendre la correction au tour de boucle suivant. Sur une note tenue, proposer une réattaque contrôlée |
| Modifier une syllabe | Recalculer seulement la phrase concernée en arrière-plan, puis la substituer à une frontière musicale |
| Ralentir ou transposer | Permettre de travailler le rythme indépendamment de la hauteur. En vue tablature, signaler les doigtés devenus impossibles |
| Enregistrer un geste | Écrire une courbe d’automatisation éditable et permettre l’annulation sans perdre le mix précédent |

Le mixeur 0.5 joue des WAV synchronisés recalculés à gain commun. Les solos historiques de la CLI sont normalisés séparément et ne conviennent pas à cette sommation. Les effets linéaires actuels sont répartis sur les pistes. Les futurs effets de bus non linéaires devront être appliqués après sommation. Le remplacement de notes ou d’instruments en direct nécessitera ensuite un moteur piloté par événements.

## Décrire le jeu des musiciens

| Piste | À conserver si l’analyse le permet | À pouvoir corriger |
| --- | --- | --- |
| Guitare de Daniela | Accordage, capo, corde, frette, accords, attaque du médiator, palm mute, étouffement, bends, slides, vibrato, hammer-on, pull-off et harmoniques | Doigté, durée réelle de résonance, technique et courbe de hauteur |
| Basse d’Ale | Cordes, frettes, jeu aux doigts ou au médiator, slap, glissés, notes fantômes, coupures et intensité | Position, octave, articulation et liaison avec la grosse caisse |
| Batterie de Pau | Fût ou cymbale, vélocité, coups simultanés, roulements, ouverture du charleston, ride, crash, accents et microtiming | Type de frappe, doublons, nuances, groove et changements de tempo |
| Chant | Paroles, langues, mots, syllabes, phonèmes, durée, hauteur continue, énergie, respiration, vibrato, portamento et chœurs | Alignement texte–notes, diction, intention, mélismes et registre |

### Tablature et ambiguïtés

Le Mi4 peut se jouer sur la corde de Mi aigu à vide, sur la corde de Si à la cinquième frette ou sur la corde de Sol à la neuvième. Une hauteur seule ne permet pas de trancher. Le logiciel doit proposer un doigté plausible et indiquer les alternatives.

Pour chaque note, énumérer les couples corde–frette autorisés par l’accordage et le manche. Pour les accords, exclure deux positions simultanées sur une même corde. Évaluer ensuite les transitions selon l’écartement, les déplacements de main, le timbre et la continuité des articulations. Verrouiller les choix de l’utilisateur. Si plusieurs prises de guitare sont superposées, proposer des pistes distinctes ou signaler le conflit. Une vidéo synchronisée fournie par le musicien pourrait aider à lever certaines ambiguïtés.

Exemple de travail pour une guitare standard, corde 1 côté aigu. Ce fragment illustre une proposition de représentation, sans prétendre transcrire un passage de The Warning.

```json
{
  "ppq": 96,
  "instrument": "electric_guitar",
  "tuning_low_to_high": [40, 45, 50, 55, 59, 64],
  "events": [
    {"tick": 0, "string": 6, "fret": 5, "duration": 48, "velocity": 108, "technique": "palm_mute"},
    {"tick": 48, "string": 5, "fret": 7, "duration": 96, "velocity": 116, "bend_cents": [[0, 0], [72, 200]]}
  ]
}
```

La hauteur, le doigté et les courbes doivent rester cohérents à l’édition. Un changement de frette recalcule la note. Une note saisie au piano roll propose des positions, sans déplacer silencieusement les doigtés verrouillés.

## Construire le son

**Cordes.** Commencer par un modèle de corde pincée de type Karplus–Strong. Faire varier l’excitation, l’amortissement, la longueur vibrante, la tension, la position du médiator et des micros. Étudier ensuite les résonances de caisse, les cordes sympathiques et les bruits de jeu. Prévoir les modèles électrique, acoustique et basse, ainsi que des banques d’échantillons et, à terme, des moteurs neuronaux interchangeables.

**Chaîne guitare.** Proposer accordeur, compresseur, overdrive, distorsion, fuzz, ampli, simulation de baffle, égalisation, chorus, delay et réverbération. Comparer à niveau constant, sauvegarder l’ordre des pédales et les réglages. Prévoir des sons clair, crunch, high gain, acoustique, chorus années 80, fuzz vintage et ambiant. Conserver les rendus OPL3 et SNES.

**Batterie.** Séparer geste et kit. Une même frappe doit pouvoir déclencher une percussion procédurale, une batterie de studio ou un kit rétro. Prévoir plusieurs échantillons par intensité et un arrêt du charleston ouvert par le fermé.

**Chant.** Partir de paroles fournies ou importées avec leur provenance, ou d’une proposition Whisper sur le chant isolé. Aligner mots et phonèmes avec la courbe CREPE, YIN ou RMVPE. Gérer plusieurs notes sur une syllabe et plusieurs syllabes sur une note. Afficher les incertitudes. Étudier une voix robotique rétro, des voix chantées synthétiques interchangeables, des chœurs et une interprétation purement instrumentale. Évaluer DiffSinger et les approches de type Vocaloid. Une traduction chantée demanderait de réadapter rythme, accents et nombre de syllabes. Le timbre et les droits des banques vocales restent distincts de la partition.

**Arrangements.** Enregistrer des préréglages metal moderne, acoustique, jazz, funk, orchestral, chiptune, Amiga 1992, AWE32, Super Nintendo, piano solo et baroque. Un changement de son conserve les notes. Une réharmonisation, une réduction piano ou un changement de groove crée une variante que l’on peut comparer et annuler.

## Architecture proposée

```mermaid
flowchart TD
    A["MP3 ou WAV"] --> B["Séparation et analyse locale"]
    B --> C["Partition et gestes estimés"]
    D["CHIP existant"] --> C
    C --> E["Éditeurs synchronisés"]
    E --> F["Partition révisée"]
    F --> G["Séquenceur et instruments"]
    G --> H["Effets et mixeur"]
    H --> I["Écoute et export audio"]
    F --> J["MIDI, tablature et CHIP Tiny"]
```

- **Analyse hors ligne** — Conserver les pistes Demucs, les propositions concurrentes, les scores de confiance, les versions et les paramètres dans un cache local. N’invalider que les étapes concernées. Basic Pitch et les modèles spécialisés restent facultatifs. Les essais actuels se font sans Qwen.
- **Session éditable** — Séparer la source musicale, les corrections humaines, les variantes, les paramètres de restitution, les automations et les ressources externes. Garder un historique d’annulation. Le MP3 et les pistes séparées peuvent rester sur la machine de travail.
- **Lecture** — Utiliser une horloge audio unique et une carte tempo–mesures. Préparer les événements à l’avance. Garder les accès disque, chargements de modèles et inférences hors du traitement audio. Gérer les notes tenues, queues d’effets et changements de position.
- **Portabilité** — Versionner séparément le schéma musical, le conteneur, le moteur et les banques. Prévoir un mode de restitution historique et un mode actualisé. En cas de ressource absente, indiquer le remplacement utilisé. Une nouvelle simulation ne peut pas retrouver un geste jamais enregistré.
- **Sorties** — WAV et MIDI existent déjà. Ajouter FLAC, pistes séparées à gain commun, tablature lisible et échange MusicXML. Étudier les formats tracker MOD, XM et IT et un lecteur autonome léger en C ou Rust.

## CHIP Tiny et la culture demoscene

Comparer tous les candidats sur la même partition. Mesurer séparément la taille du lecteur, les banques, le modèle d’analyse, le temps de calcul, la mémoire et le coût amorti sur une bibliothèque. Le rapport au MP3 exprime la taille d’une réinterprétation.

1. **Sans perte** — Étendre CHP1 avec un dictionnaire de riffs, transpositions, motifs de batterie, répétitions et résidus exacts. Comparer systématiquement au gzip, au MIDI compressé et au meilleur encodage actuel. Garder le plus petit résultat vérifié.
2. **Avec pertes explicites** — Essayer une quantification temporelle adaptative, des accords et rythmes paramétriques, des roulements procéduraux et un vibrato décrit par fréquence, amplitude, phase et enveloppe. Distinguer les variations volontaires des erreurs de transcription. Préserver une copie intégrale.
3. **Budget strict** — Viser 16, 8, 4 puis 1 Kio pour la partition entière, en comptant en-tête et dictionnaires. Les noms envisagés `--tiny` et `--4k` ne sont pas encore des options disponibles. Si le budget est impossible, afficher le meilleur résultat et les compromis nécessaires.

Pour une partition riche d’environ 3 min 26 s, une première hypothèse de budget est de 3–8 Ko pour la guitare, 1–3 pour la basse, 3–6 pour la batterie, 3–6 pour la mélodie vocale, 2–5 pour les paroles et phonèmes, 3–10 pour l’expression et 0,5–1 pour les métadonnées. **Total exploratoire de 15,5 à 39 Ko**, hors banques, cache, automations de session et lecteur. Ce budget reste à vérifier sur des données annotées.

La recherche de couplets et refrains communs peut aussi servir à la transcription. Aligner les occurrences, signaler une note isolée qui diverge de ses voisines et écouter les variantes avant de corriger. Une répétition légèrement différente peut être intentionnelle.
