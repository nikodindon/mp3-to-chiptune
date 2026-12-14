# MP3 to Chiptune

**Combien d’octets faut-il pour reconnaître une chanson ?**

MP3 to Chiptune analyse un enregistrement et en tire une petite partition à quatre voix. Six profils permettent de comparer les couleurs sonores des consoles et des ordinateurs rétro. Une fois la partition créée, on peut supprimer la copie de travail du MP3 et changer le rendu à volonté.

**Prototype 0.1.2** · Python 3.10+ · NumPy · FFmpeg · CPU · Utilisable hors ligne

[Écouter la source](examples/demo.mp3) · [Écouter le rendu WAV](examples/song.wav) · [MIDI](examples/song.mid) · [Partition compacte](examples/score.chip) · [Partition lisible](examples/score.json)

## Première expérience

La démo originale de 16 secondes contient une mélodie de 32 notes jouée deux fois, une basse et une pulsation. Le moteur estime le tempo à 120 BPM et la tonalité à la mineur.

| Fichier | Octets mesurés | Usage |
| --- | ---: | --- |
| demo.mp3 | 193 580 | Enregistrement de départ |
| score.chip | 842 | Partition compressée, rejouable avec le moteur |
| song.mid | 2 231 | Édition dans un séquenceur |
| song.wav | 1 025 512 | Écoute directe du rendu |

Le fichier CHIP représente ici **0,43 %** du poids du MP3, hors lecteur et dépendances. C’est une réinterprétation avec pertes. La voix, le timbre original, le mixage et les nuances d’interprétation ne sont pas conservés. Le motif répété et le mix très clair favorisent cette démo. Le WAV sert à écouter le résultat et peut peser beaucoup plus lourd que la source.

Dans l’esprit de [Mnemo](https://github.com/nikodindon/mnemo) et de la demoscene, le projet cherche la plus petite description musicale qui garde un morceau reconnaissable.

## Installation

### Linux Mint / Ubuntu

```bash
sudo apt install git python3-venv ffmpeg
git clone https://github.com/nikodindon/mp3-to-chiptune.git
cd mp3-to-chiptune
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows PowerShell

Avec Git, Python et FFmpeg dans le PATH, vérifie que `ffmpeg -version` fonctionne puis lance ces commandes.

```powershell
git clone https://github.com/nikodindon/mp3-to-chiptune.git
cd mp3-to-chiptune
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe chip.py examples/demo.mp3
Start-Process .\out\demo\listen.html
```

Sous Windows, remplace ensuite `python` par `.\.venv\Scripts\python.exe` si l’environnement est inactif.

## Choisir un profil sonore

```bash
python chip.py -nes morceau.mp3
python chip.py -gb morceau.mp3
python chip.py -snes morceau.mp3
python chip.py -opl3 morceau.mp3
python chip.py -amiga morceau.mp3
python chip.py -awe32 morceau.mp3
```

| Option | Son | Dossier par défaut |
| --- | --- | --- |
| `-nes` ou aucune | Rendu original mono, deux impulsions, triangle et percussions | `out/morceau/` |
| `-gb` ou `-gameboy` | Impulsions 50 % et 12,5 %, basse sur 32 points à 4 bits, bruit et panoramique | `out/morceau-gb/` |
| `-snes` | Échantillons PCM bouclés, vibrato, cordes, percussions et écho stéréo | `out/morceau-snes/` |
| `-opl3` | Synthèse FM, modulation avec enveloppe et attaque métallique | `out/morceau-opl3/` |
| `-amiga` | Boucles PCM 8 bits, panoramique séparé façon tracker | `out/morceau-amiga/` |
| `-awe32` | Tables d’ondes superposées, attaque de cloche, chorus et réverbération stéréo | `out/morceau-awe32/` |

Les options acceptent aussi deux tirets. Choisis un seul profil par commande. Avec `-o`, utilise des dossiers distincts pour conserver chaque version.

**Changer de son sans refaire l’analyse** prend une seule commande après la première conversion.

```bash
python chip.py -snes out/morceau/score.chip -o out/remix
```

Le profil change le WAV et son libellé dans la page d’écoute. Le MIDI et la partition CHIP v1 restent communs aux six rendus. La version SNES fabrique ses propres échantillons courts à partir d’harmoniques et ajoute des cordes à partir des notes de l’arpège. Aucun fichier de jeu, ROM ou banque sonore externe requis. Ces styles sont des interprétations libres, sans émulation matérielle exacte. Le choix du profil ne corrige pas les erreurs de transcription.

## Convertir et comparer

```bash
python chip.py examples/demo.mp3
xdg-open out/demo/listen.html

python chip.py "/chemin/mon morceau.mp3" -o out/essai
xdg-open out/essai/listen.html
```

Dans la page, sélectionne le MP3 original pour la piste A. Lance la lecture puis bascule entre A et B au même instant. Le navigateur lit les fichiers localement. Garde la page et ses fichiers de sortie ensemble. Tu peux aussi ouvrir directement le WAV dans ton lecteur.

- Sans `-o`, les résultats vont dans `out/<nom du morceau>/`. Réutiliser le dossier remplace les sorties précédentes.
- Si le rythme paraît trop lent ou trop rapide, essaie `python chip.py morceau.mp3 --bpm 128 -o out/128`. Le tempo manuel accepte 40 à 240 BPM.
- Le décodeur accepte aussi les WAV et FLAC lisibles par FFmpeg depuis un flux. Le morceau entier est traité en mémoire. Pour un premier essai, privilégie un refrain de 20 à 30 secondes.
- Le MIDI contient les notes. Son timbre dépend de ton synthétiseur MIDI. Le WAV restitue le son du moteur intégré.

### Rejouer sans MP3

```bash
python chip.py examples/score.chip -o out/replay
python chip.py examples/score.json -o out/edit
```

Le rendu d’une partition existante nécessite uniquement Python et NumPy. Le tempo du fichier fait foi. Utilise des partitions de confiance, le lecteur expérimental ne limite pas encore la taille décompressée ni la durée déclarée.

## Fonctionnement

1. **Décodage** — FFmpeg convertit le morceau en mono à 16 kHz.
2. **Analyse** — Une fenêtre de 128 ms avance toutes les 10 ms. Le moteur mesure les pics spectraux par demi-ton, estime le tempo par autocorrélation des attaques et compare la distribution des notes à des profils majeurs et mineurs.
3. **Arrangement** — Sur une grille de doubles croches, le moteur choisit une note dominante par registre, fusionne les notes voisines identiques et estime une triade toutes les huit cases. Il compose un arpège et une batterie régulière sur les passages actifs.
4. **Synthèse** — Le moteur rejoue la partition en PCM 16 bits à 32 kHz. Une graine fixe stabilise le bruit des percussions. Le tableau décrit le profil NES par défaut.

| Piste | Origine | Son | Canal MIDI |
| --- | --- | --- | ---: |
| lead | Pic dominant du registre supérieur | Impulsion 25 % | 1 |
| bass | Pic grave avec stabilisation | Triangle | 2 |
| pulse | Arpège composé sur la triade estimée | Carré | 3 |
| drums | Motif généré | Grosse caisse, caisse claire, charleston | 10 |

## Format Music IR v1

`score.chip` contient le même JSON UTF-8 que `score.json`, compressé avec gzip. Aucun échantillon sonore ni poids de modèle. Voir [un fichier complet](examples/score.json).

| Champ | Sens |
| --- | --- |
| version | Entier 1 |
| bpm | Tempo global, en noires par minute |
| samples16k | Durée exprimée en échantillons à 16 kHz |
| key | Tonalité estimée, par exemple Amin |
| chords | Une triade par huit cases, ou un tiret pour le silence |
| tracks | Quatre listes d’événements triés, sans chevauchement dans une piste |

Chaque événement contient `[début, durée, note MIDI]`. Les deux premières valeurs sont en doubles croches. À 120 BPM, `[8, 2, 69]` joue un la 440 Hz de 1,00 à 1,25 seconde sur la piste mélodique. Les percussions utilisent les notes 36, 38 et 42.

Les pistes pilotent le rendu. Modifier uniquement les annotations de tonalité ou d’accords ne régénère pas l’arrangement. En cas de changement de tempo, adapte aussi la durée pour éviter une coupure ou un silence final.

## Limites actuelles

Le moteur travaille sur le mix complet. Une guitare forte peut remplacer le chant, une harmonique peut déplacer la mélodie d’une octave et deux notes identiques consécutives peuvent fusionner. La grille commence à zéro, sans détection du premier temps. Le tempo est fixe, la batterie suit un motif en 4/4 et les accords sont limités aux triades majeures et mineures. La structure couplet/refrain reste à détecter.

Aucun modèle ni service distant ne participe à la version 0.1. Le premier objectif est de mesurer ce que le traitement du signal seul permet déjà de faire.

## Feuille de route

- [x] **0.1 · Première écoute** — CLI, démo originale, analyse spectrale, quatre pistes, MIDI type 1, WAV, CHIP, comparaison locale et tests.
- [x] **0.1.1 · Profils** — NES, Game Boy et SNES, sorties distinctes et relecture des anciennes partitions.
- [x] **0.1.2 · Micro-informatique** — OPL3, Amiga et AWE32 avec timbres originaux, sans banque propriétaire.
- [ ] **0.2 · Transcription** — Caler le premier temps, détecter les répétitions de notes, suivre les changements de tempo et proposer une séparation optionnelle voix/basse/batterie. Comparer les erreurs de notes sur des extraits annotés.
- [ ] **0.3 · Arrangement** — Repérer les motifs et les sections. Tester un LLM local via llama.cpp ou LiteLLM sur les événements symboliques. Valider ses propositions et conserver le mode sans modèle.
- [ ] **0.4 · Taille** — Encoder les motifs répétés, les transpositions et les écarts temporels. Comparer à MIDI compressé et JSON gzip sur les mêmes partitions, en comptant séparément le lecteur.
- [ ] **0.5 · Atelier** — Import graphique, écoute piste par piste, réglage des niveaux, édition des timbres, export tracker à étudier.

## Développement

```bash
python -m unittest -v
python demo.py
python chip.py demo.mp3
```

Les tests fabriquent un MP3 temporaire, contrôlent le tempo et les hauteurs, vérifient le silence, les entiers de longueur variable MIDI et la reproduction à l’octet près du WAV et du MIDI après suppression de la source dans le même environnement. Le script de démo refuse d’écraser un fichier existant.

Pour signaler un problème, indique la version de Python et de FFmpeg, la commande, le tempo estimé et le passage concerné. Pour toute contribution audio, utilise une création originale ou un extrait dont tu peux autoriser la redistribution.
