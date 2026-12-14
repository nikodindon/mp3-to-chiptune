# Feuille de route de CHIP Studio et CHIP Tiny

[README](README.md) · [Conception du studio](docs/CHIP-STUDIO.md) · [Mesures actuelles](README.md#encodage-et-mesures)

**Version 0.5.0 — console locale.** Lancer `python mixer.py`. La recette audio sur le Nitro reste à réaliser. Les numéros suivants proposent un ordre de développement, sans échéance annoncée. Ils sont indépendants des versions de la partition Music IR et du conteneur CHP1.

## Démonstration cible

Ouvrir *Kerosene*, boucler un refrain, isoler la basse et la ralentir à 70 %. Corriger le doigté en suivant la tablature. Réintroduire la batterie et faire passer la guitare du clair au saturé pendant la lecture. Enregistrer ce changement, comparer au mix initial puis exporter un fichier miniature. Rouvrir la session le lendemain et retrouver les réglages au même endroit.

## Acquis et validations restantes

| État | Périmètre |
| --- | --- |
| Livré | Console graphique locale, CLI, comparaison HTML, six profils rétro, MIDI, WAV, CHIP v1 à v3, compression compacte vérifiée |
| Essayé sur le Nitro | Séparation Demucs manuelle par segments de 4 s, import des pistes, YIN, CREPE CUDA, Studio et mode fidélité |
| Expérimental | Raccourci Demucs automatique, Basic Pitch, arbitrage symbolique par serveur local, fiabilité des classes de percussions |
| À construire | Synthèse par événements en temps réel, gestes instrumentaux, tablatures, effets interactifs, voix chantée et budgets stricts |

## 0.5

### Premier livrable — mixeur graphique local

**But.** Ouvrir une partition déjà produite et écouter ses quatre pistes immédiatement après la préparation initiale. Garder la CLI comme moyen de reproduire les tests.

- [x] **0.5.0 — Pistes synchronisées.** Extraire le rendu de chaque piste avant normalisation finale. Garder un gain commun, répartir les effets linéaires sur les pistes avant sommation et conserver le mode de restitution historique. Créer une session de démonstration à partir des fichiers du dépôt.
- [x] **0.5.1 — Transport.** Ouvrir une session ou une partition, afficher position, durée et curseur commun. Ajouter lecture, pause, déplacement, boucle A/B et raccourcis clavier. Tester les reprises au milieu d’une note tenue.
- [x] **0.5.2 — Console.** Quatre tranches pour chant, guitare, basse et batterie. Faders, panoramiques, mute, solo, indicateurs de crête et gain général. Lisser les transitions et permettre une remise à zéro.
- [x] **0.5.3 — Session persistante.** Sauvegarder les réglages, les boucles et la partition. Intégrer la partition portable et rattacher la référence, l’annulation et les variantes A/B. Exporter le mix WAV ainsi que les quatre pistes alignées.
- [x] **0.5.4 — Import audio.** Intégrer la conversion existante dans une tâche de fond avec progression, annulation et cache. Accepter MP3, WAV, dossier Demucs et fichiers CHIP. Exposer les réglages CPU/GPU, profils, fidélité et compression.

**Recette à valider sur matériel réel.** Sur Linux Mint, ouvrir la démo du dépôt puis une partition locale de Kerosene. Lancer dix boucles, déplacer les faders, couper et réactiver chaque piste sans dérive du curseur. Vérifier la somme des pistes avant effets et normalisation. Réouvrir la session, comparer les réglages et la durée du WAV exporté. Rester utilisable sans GPU pour la lecture. Publier les mesures des interruptions audio et du délai entre geste et son.

## 0.6 — Séquenceur et édition en lecture

- [ ] Définir les identifiants stables de notes et de pistes, une carte de tempo variable, les mesures, les repères et les régions. Lire et convertir les anciennes partitions sans écraser les originaux.
- [ ] Passer des pistes prérendues à un ordonnanceur d’événements avec anticipation et moteur de synthèse par blocs. Précharger les ressources et mesurer la latence.
- [ ] Synchroniser arrangement, piano roll, grille de batterie et courbes d’expression. Modifier hauteur, durée, attaque, vélocité et pitch bend. Ajouter transposition, tempo, métronome et quantification réversible.
- [ ] Enregistrer les automations, permettre plusieurs prises et restituer les gestes à l’export. Ajouter les contrôleurs MIDI après stabilisation du transport.

**Recette.** Modifier une note dans une boucle, l’entendre au tour suivant puis annuler. Changer de tempo sans modifier la hauteur. Vérifier les notes tenues, l’absence de notes bloquées après un saut et l’alignement du rendu exporté.

## 0.7 — Tablatures et gestes instrumentaux

- [ ] Estimer l’accordage et le capo, permettre leur saisie et gérer plusieurs manches. Convertir les notes en candidats corde–frette, rejeter les positions impossibles et proposer des alternatives.
- [ ] Optimiser le parcours de la main sur une phrase. Détecter les superpositions de plusieurs guitares et conserver les positions verrouillées. Synchroniser manche, tablature défilante et piano roll.
- [ ] Annoter les articulations de guitare et basse, le jeu de batterie et les variations d’intensité. Comparer les transcriptions à des passages joués et annotés volontairement.
- [ ] Exporter une tablature imprimable. Évaluer MusicXML pour la transmission de l’accordage, des positions et des articulations.

**Recette.** Un musicien peut rejouer un extrait depuis la tablature. Chaque position produit la hauteur attendue et les conflits sont signalés. Une correction de corde reste présente après sauvegarde. Mesurer séparément justesse des hauteurs et accord avec le doigté observé.

## 0.8 — Instruments et effets en direct

- [ ] Développer une première corde pincée, puis des modèles de guitare électrique, acoustique et basse. Comparer aux synthétiseurs existants et à une banque partagée.
- [ ] Ajouter ampli, baffle, égalisation, dynamique et pédales. Rendre leur ordre éditable. Sauvegarder les préréglages clair, crunch, metal, fuzz et ambiant.
- [ ] Ajouter des kits de batterie, des variations d’attaque et des groupes d’étouffement. Proposer des préréglages de groupe et un système de banques versionnées.
- [ ] Permettre le changement d’instrument pendant la lecture par préchargement et fondu. Restaurer l’état précédent si un chargement échoue.

**Recette.** Sur une même boucle, alterner guitare claire, saturée et acoustique sans redémarrage du transport. Comparer à niveau constant. Exporter la transition automatisée et vérifier que les notes de la partition sont inchangées.

## 0.9 — Atelier vocal

- [ ] Importer des paroles ou proposer une transcription locale par Whisper. Aligner mots, syllabes et phonèmes avec notes, respirations et intensité. Éditer les erreurs et les mélismes.
- [ ] Comparer YIN, CREPE et RMVPE sur des phrases annotées. Distinguer erreurs d’octave, vibrato et glissando. Préserver une version instrumentale.
- [ ] Prototyper une première voix synthétique, puis évaluer des banques chantées, des chœurs et une approche de type DiffSinger. Mettre les phrases en cache et recalculer uniquement la zone modifiée.
- [ ] Étudier l’adaptation chantée multilingue et les changements de registre après validation de la diction et du rythme.

**Recette.** Déplacer une syllabe, écouter la phrase régénérée et vérifier que les pistes instrumentales sont inchangées. Évaluer l’intelligibilité, la justesse et le placement rythmique séparément.

## 1.0 — Studio local utilisable au quotidien

- [ ] Rendre reproductible l’installation Linux Mint, documenter Windows et tester les profils CPU seul et GPU 4 Go pour l’analyse.
- [ ] Ajouter récupération de session, migrations, inventaire des banques et diagnostic des ressources manquantes. Tester hors ligne sur une installation vierge.
- [ ] Exporter session, CHIP, MIDI, WAV, FLAC et tablatures. Étudier l’export tracker et rendre visibles les pertes propres à chaque format.
- [ ] Livrer des exemples originaux, un guide de première séance et une matrice de compatibilité des lecteurs et des projets.

**Recette.** Réaliser la démonstration cible de bout en bout, exporter, déplacer et rouvrir le projet sur une seconde machine. Vérifier le fonctionnement sans service distant et sans modèle vocal installé pour un projet instrumental.

## CHIP Tiny — développement parallèle

Le premier chantier Tiny peut avancer dès 0.5. Les budgets visent la partition distribuée, en comptant en-tête, motifs et données nécessaires au décodage. Le lecteur et les banques partagées sont mesurés séparément.

| Étape | Expérience | Critère de passage |
| --- | --- | --- |
| T1 · Inspection | Afficher codec retenu, événements, points de pitch bend, octets par piste, temps et mémoire. Comparer gzip, CHP1 et MIDI compressé | Même corpus et mêmes paramètres, résultats reproductibles |
| T2 · Motifs sans perte | Identifier riffs, transpositions, motifs de batterie, couplets et refrains. Encoder les différences exactes | Partition restituée à l’identique. Garder l’ancien encodage si le dictionnaire coûte plus cher |
| T3 · Réduction musicale | Essayer vibrato paramétrique, accords, rythmes procéduraux, quantification et simplification des courbes | Nouveau fichier distinct, rapport des changements, écoute A/B et possibilité de revenir à l’original |
| T4 · Défi disquette | Chercher la meilleure variante sous 16, 8, 4 puis 1 Kio. Tester d’abord 4 096 octets sur Kerosene Studio | Respect strict du plafond ou échec explicite. Mesurer la reconnaissance à l’aveugle |
| T5 · Lecteur autonome | Comparer un lecteur C ou Rust et le moteur Python, sur CPU seul | Publier taille totale, débit, mémoire et coût amorti pour 1, 10 et 100 morceaux |

## Protocole commun

- **Corpus.** La démo originale vérifie les régressions. Copper Bullets sert à l’écoute des désaccords vocaux vers 30, 80 et 115 s. Kerosene sert de deuxième morceau pour l’analyse rythmique et la taille. Les enregistrements et pistes Demucs personnels restent locaux.
- **Fidélité.** Annoter de courts passages, mesurer hauteurs correctes, notes manquées ou ajoutées, précision des attaques et durée. Comparer les classes de percussion. Écouter à volume comparable. Un nombre de notes plus faible ne prouve pas une amélioration.
- **Temps réel.** Relever périphérique, fréquence d’échantillonnage, taille du tampon, charge CPU, mémoire, latence et interruptions. Tester les boucles, le déplacement et les changements de banque sous charge.
- **Compression.** Comparer les encodages d’une seule partition à la fois. Pour un mode sans perte, vérifier les événements, puis les WAV et MIDI avec une version identique du moteur. Pour un mode avec pertes, publier les compromis avec la taille.
- **Recherche optionnelle.** Valider le raccourci Demucs et Basic Pitch, puis tester le consensus entre refrains. Garder Qwen, llama.cpp et LiteLLM facultatifs. Le développement du mixeur et du format doit rester indépendant de ces services.
