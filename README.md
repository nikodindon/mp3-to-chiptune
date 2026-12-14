# MP3 to Chiptune

**Combien d’octets faut-il pour reconnaître une chanson ? Et que peut-on encore changer pendant qu’elle joue ?**

MP3 to Chiptune transforme un enregistrement en une partition compacte à quatre pistes. Le même fichier CHIP peut sonner comme une NES, une Game Boy, une Super Nintendo, une carte OPL3, un Amiga ou une AWE32. Le lecteur reconstruit le son à partir des événements musicaux. Une fois la partition créée, il peut la rejouer sans le MP3, Demucs, CREPE ni GPU.

**Aujourd’hui · Prototype 0.5.0** · Python 3.10+ · NumPy · FFmpeg pour le décodage · Traitement local

[Écouter la source](examples/demo.mp3) · [Écouter le rendu](examples/song.wav) · [Partition CHIP](examples/score.chip) · [MIDI](examples/song.mid) · [JSON](examples/score.json)

[Console graphique](#console-graphique-05) · [Installation](#installation) · [Essai sur GTX 1050](#demucs-sur-gtx-1050) · [Studio 0.4](#studio-04) · [Vision du logiciel](docs/CHIP-STUDIO.md) · [Feuille de route](ROADMAP.md)

## Console graphique 0.5

Depuis le dépôt, avec l’environnement Python activé, lancer le mixeur local.

```bash
python mixer.py
```

Le navigateur ouvre [CHIP Studio](http://127.0.0.1:8765) et charge la démo. Par défaut, le serveur écoute sur 127.0.0.1. Garder le terminal ouvert. Arrêter avec Ctrl+C. Pour ouvrir directement le fichier créé sur le Nitro, utiliser cette commande à la place.

```bash
python mixer.py out/kerosene-both/score.chip
```

Aucune nouvelle dépendance Python. Un navigateur récent avec Web Audio est nécessaire. Pour choisir un autre port ou empêcher l’ouverture automatique, utiliser `python mixer.py --port 8766 --no-browser`. Un seul traitement à la fois par serveur.

### Écoute sur le réseau local

Pour une session ponctuelle, lancer `python mixer.py --host 0.0.0.0 --port 8765 --no-browser`. Pour conserver ce choix, copier le modèle une fois à la racine du dépôt.

```bash
cp -n .env.example .env
python mixer.py out/kerosene-both/score.chip
```

Le modèle contient les réglages suivants.

```dotenv
CHIP_HOST=0.0.0.0
CHIP_PORT=8765
CHIP_OPEN_BROWSER=false
```

Relancer le serveur après modification. Les options CLI priment sur les variables système, puis sur le fichier `.env` situé à côté de mixer.py et ignoré par Git. Utiliser `--browser` ou `--no-browser` pour forcer le comportement. Une adresse IPv4 précise permet de limiter l’écoute à une interface.

Depuis un autre appareil, utiliser l’IPv4 du serveur affichée par `hostname -I` et le port choisi, par exemple `http://192.168.1.42:8765`. L’adresse 0.0.0.0 désigne toutes les interfaces IPv4. La console est en HTTP sans authentification. Les clients qui peuvent la joindre peuvent ouvrir la partition initiale et lancer ou interrompre les traitements. Limiter l’accès au réseau de confiance et ne pas rediriger le port sur Internet. Le son est joué par le navigateur client.

### Première écoute

1. **Lecture** ou Espace lance les quatre pistes. Cliquer sur une onde pour se déplacer. Poser les repères A et B pendant la lecture, puis activer la boucle avec L. Le bouton de retour rejoint A quand la boucle est active.
2. **S** isole une ou plusieurs pistes et **M** les coupe. Régler volumes, panoramiques et master. Le vumètre est indicatif. En cas d’écrêtage signalé à l’export, baisser le master.
3. **Mémoriser le mix**, modifier les réglages et utiliser **Comparer** pour alterner entre deux balances au même instant. **Original** passe au fichier source quand il est disponible. Pour une partition seule, sélectionner le MP3 correspondant.
4. **Sauver la session** télécharge un JSON portable contenant la partition, le profil, la position, les repères, la boucle, les réglages et le mix mémorisé. Le rouvrir dans **Importer**. L’enregistrement de référence est à rattacher séparément. Garder les fichiers de session en local.
5. **Exporter** propose le mix WAV stéréo complet avec les faders, panoramiques, solos, mutes et master actuels. La boucle et l’écoute de référence n’affectent pas le rendu. Les pistes WAV individuelles sont synchronisées avant faders avec gain commun. Les exports MIDI et CHIP représentent la partition, sans les réglages de la console.

### Import et traitement

- Ouvrir un fichier CHIP, une partition JSON, une session ou un enregistrement MP3, WAV ou FLAC. Pour une nouvelle analyse audio, ouvrir les réglages et indiquer éventuellement le tempo, le dossier Demucs du morceau ou le lancement de Demucs (CPU/CUDA, segments de 2, 4 ou 6 secondes). L’installation Demucs reste facultative.
- Pour réutiliser les pistes du Nitro, sélectionner le mix puis le dossier contenant directement vocals.wav, guitar.wav (ou other.wav), bass.wav et drums.wav. La fidélité active le suivi harmonique et la batterie enrichie. Pour retrouver précisément le chant CREPE ou YIN déjà calculé en CLI, importer le CHIP Studio existant.
- Le serveur prépare les pistes en arrière-plan, affiche les étapes et conserve un cache temporaire jusqu’à sa fermeture. L’import est limité à 1 Gio et le rendu à 15 minutes. Prévoir de la RAM et de l’espace temporaire, surtout avec Demucs. Utiliser uniquement des partitions et sessions de confiance.
- Changer de profil relance la synthèse depuis la partition et suspend la lecture. Le mixage est interactif. Les modifications note par note et les pédales en lecture restent prévues pour les prochaines versions.

### Validation de la console

`python -m unittest -q` couvre notamment la somme des pistes à gain commun sur les six profils, le serveur, l’import audio, le cache et le chargement CHIP. Sur la partition historique v2 de Copper Bullets, les quatre WAV AWE32 contiennent chacun 7 086 950 trames à 32 kHz. Les effets linéaires existants sont calculés séparément sur chaque piste avant la console. À réglages neutres, leur somme restitue le bus original à un gain et aux arrondis PCM près. Les panoramiques s’appliquent après ces effets.

Pour la recette sur matériel réel, vérifier dix tours de boucle, la reprise après déplacement, le mix mémorisé et la réouverture de la session. Comparer les WAV sur la même installation. La mesure de latence et la vérification d’écoute sur le Nitro restent ouvertes.

## La suite de CHIP Studio

Imaginons une séance sur *Kerosene*. Pendant le refrain, on isole la basse d’Ale. On ralentit à 70 % et on suit le doigté proposé sur le manche. On corrige une frette, on réactive la batterie de Pau et on passe la guitare de Daniela du son clair à la saturation. **La lecture continue au même endroit.** On peut enregistrer les mouvements des potentiomètres, annuler une correction et revenir au premier mix.

La console 0.5 permet déjà de mixer et de boucler les pistes. La tablature, le changement de vitesse, les automations et la synthèse chantée restent des objectifs.

| Deux usages de la même partition | Question à résoudre |
| --- | --- |
| **CHIP Studio** | Quels détails du jeu des musiciens faut-il garder pour pouvoir changer d’instruments, de son et d’interprétation pendant la lecture ? |
| **CHIP Tiny** | Jusqu’où peut-on réduire la partition tout en gardant le morceau reconnaissable ? |

L’idée vient de [Mnemo](https://github.com/nikodindon/mnemo), des trackers et de la demoscene. Conserver les gestes musicaux permet de confier leur restitution à plusieurs générations de lecteurs. Une nouvelle simulation d’ampli pourrait ainsi servir à toute la bibliothèque. Pour retrouver un ancien rendu, il faudra aussi conserver les versions des moteurs, des banques et des réglages.

### Ce que montrent déjà les essais

Sur le Nitro équipé d’une GTX 1050, la version compacte de *Kerosene* tient dans **7 817 octets pour 3 min 26 s**. À taille égale, une disquette de 1 474 560 octets contiendrait théoriquement 188 partitions, soit près de onze heures de musique avant formatage et sans le lecteur.

| Kerosene · MP3 original de 8 625 162 octets | CHIP gzip | CHIP compact | Gain sur la même partition |
| --- | ---: | ---: | ---: |
| Arrangement 0.3.1 avec CREPE et flûte | 18 156 | 7 817 | 56,9 % |
| Arrangement 0.4 avec basse et batterie enrichies | 23 295 | 10 725 | 54,0 % |

La transcription est une réinterprétation avec pertes. La compression compacte conserve les événements de la partition. Les 2 908 octets supplémentaires du second arrangement financent notamment les nuances rythmiques. [Détail des mesures et des limites](#encodage-et-mesures).

**Premier jalon graphique** — Ouvrir un morceau existant, écouter les quatre pistes synchronisées, régler les niveaux et les panoramiques, isoler une piste puis sauvegarder et rouvrir le mix. [Voir les critères du premier prototype](ROADMAP.md#05).

## Première expérience avec le mode classique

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

Le profil change le WAV et son libellé dans la page d’écoute. Le MIDI et la partition CHIP restent communs aux six rendus. La version SNES fabrique ses propres échantillons courts à partir d’harmoniques et ajoute des cordes à partir de la piste d’accompagnement. Aucun fichier de jeu, ROM ou banque sonore externe requis. Ces styles sont des interprétations libres, sans émulation matérielle exacte. Le choix du profil ne corrige pas les erreurs de transcription.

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

## Transcription 0.2

Par défaut, le moteur travaille sur CPU sans modèle. Il utilise le centre de la stéréo pour suivre le chant et la différence gauche/droite pour l’accompagnement. Il mesure les harmoniques toutes les 20 ms et choisit une trajectoire de notes et de silences par programmation dynamique (Viterbi). Un creux d’énergie peut déclencher une nouvelle attaque à hauteur identique.

La détection du tempo compare les pulsations sur seize temps, entre 75 et 181 BPM. Les notes conservent leur position réelle à la précision de l’analyse. Les attaques de percussion sont classées par bande de fréquences. Une erreur de tempo affecte surtout le métronome MIDI et les effets synchronisés.

| Piste | Mix stéréo | Avec pistes séparées |
| --- | --- | --- |
| lead | Harmoniques centrées | vocals.wav |
| bass | Registre grave central | bass.wav |
| pulse | Accompagnement latéral | guitar.wav ou other.wav |
| drums | Attaques du mix | drums.wav |

### Séparation facultative

```bash
python chip.py -awe32 morceau.mp3 -o out/stereo
python chip.py -awe32 morceau.mp3 --stems dossier_des_pistes -o out/pistes
python chip.py -awe32 morceau.mp3 --demucs -o out/demucs
python chip.py -awe32 morceau.mp3 --classic -o out/classique
```

Avec `--stems`, place les quatre WAV du tableau directement dans le dossier, synchronisés dès le début du mix. Les écarts de durée supérieurs à 100 ms sont refusés. Une piste silencieuse est admise.

Avec `--demucs`, installe au préalable Demucs et ses dépendances dans un environnement Python compatible (`python -m pip install demucs`). Le programme lance `python -m demucs -n htdemucs_6s` et lit les quatre pistes utiles dans un dossier temporaire. Le premier lancement peut télécharger des poids. Prévois du temps de calcul et de l’espace pour six pistes WAV. Les pistes piano et other du modèle à six sources sont ignorées. Cette intégration reste expérimentale. Le test automatisé couvre l’import WAV sans installer de modèle.

Avec `--classic`, le moteur 0.1 conserve la grille en doubles croches, les accords, la batterie régulière et l’arpège généré. Les anciennes partitions restent lisibles. Repars de l’enregistrement pour bénéficier de la nouvelle transcription.

## Demucs sur GTX 1050

**Essai du 14 décembre 2026 · The Warning — Copper Bullets · Linux Mint**

Sur un Acer Nitro AN515-52 équipé d’un Core i5-8300H et d’une GTX 1050 mobile de 4 Go, la première séparation de **3 min 41 s de musique a pris 51,269 s**, téléchargement du modèle compris. La commande a terminé sans erreur de mémoire. À l’écoute, le testeur a trouvé la séparation du chant, de la guitare, de la basse et de la batterie particulièrement convaincante.

| Mesure | Résultat observé |
| --- | --- |
| GPU vu par PyTorch | GeForce GTX 1050 · capacité de calcul 6.1 · 3,94 Gio |
| Mémoire vidéo utilisée | Environ 1 400 Mo relevés dans `nvidia-smi` pendant le traitement. Le pic exact n’a pas été enregistré |
| Modèle | `htdemucs_6s` · 6 sources · téléchargement initial de 52,4 Mo |
| Barre de progression Demucs | 39 s · 5,62 secondes de musique par seconde de calcul |
| Temps total mesuré par `time` | 51,269 s, soit environ 4,3 fois la vitesse de lecture |
| Temps CPU utilisateur / système | 68,666 s / 5,679 s, cumulés sur les threads |
| Pistes écoutées | WAV PCM 16 bits, stéréo, 44,1 kHz · 3 min 41,45 s |

Le chronométrage couvre uniquement la commande Demucs. La transcription et les rendus chiptune ont été lancés ensuite. Cet essai valide **Demucs lancé séparément puis `chip.py --stems`**. Le raccourci `--demucs` utilise les réglages par défaut et supprime les pistes temporaires.

### 1. Reproduire l’environnement

Le test a utilisé Python 3.12, PyTorch 2.5.1+cu118, CUDA 11.8 côté PyTorch, torchaudio 2.5.1, Demucs 4.0.1, NumPy 1.26.4, SoundFile 0.14.0 et ffplay 6.1.1. Prévoir un pilote NVIDIA fonctionnel et les prérequis de la section [Installation](#installation). Pour une installation neuve, partir du répertoire personnel.

```bash
cd "$HOME"
git clone https://github.com/nikodindon/mp3-to-chiptune.git
cd mp3-to-chiptune
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
pip install torch==2.5.1 torchaudio==2.5.1 \
    --index-url https://download.pytorch.org/whl/cu118
pip install "numpy<2" soundfile
pip install demucs==4.0.1
pip install -r requirements.txt
pip check
```

Si le dépôt et l’environnement sont déjà installés, reprendre avec `cd "$HOME/mp3-to-chiptune"` puis `source .venv/bin/activate`. Le contrôle `pip check` n’a signalé aucune dépendance cassée.

```bash
python - <<'PY'
import torch
print("PyTorch :", torch.__version__)
print("CUDA :", torch.version.cuda)
print("GPU disponible :", torch.cuda.is_available())
if torch.cuda.is_available():
    print("GPU :", torch.cuda.get_device_name(0))
    print("Architecture :", torch.cuda.get_device_capability())
    print("VRAM :", round(torch.cuda.get_device_properties(0).total_memory / 1024**3, 2), "Gio")
    print("Test CUDA :", torch.ones(3, device="cuda"))
PY
```

Le dernier affichage doit montrer un tenseur sur `cuda:0`. Pour suivre la mémoire pendant la séparation, ouvrir un second terminal et lancer `watch -n 0.5 nvidia-smi`.

### 2. Séparer les six sources

Depuis la racine du dépôt, copier le MP3 local dans `inputs`. Le morceau et les pistes extraites ne sont pas distribués avec le projet.

```bash
mkdir -p inputs
cp "10 - Copper Bullets.mp3" inputs/copper.mp3

time python -m demucs \
    -n htdemucs_6s \
    -d cuda \
    --segment 4 \
    --overlap 0.25 \
    --shifts 1 \
    -j 0 \
    -o separated \
    inputs/copper.mp3
```

Les segments de 4 secondes limitent la mémoire de travail. Deux segments successifs se recouvrent sur 25 % de leur durée. Le test utilise un seul décalage et aucun processus de calcul supplémentaire. Au premier lancement, Demucs a placé `5c90dfd2-34c22ccb.th` dans `$HOME/.cache/torch/hub/checkpoints/`.

### 3. Écouter les pistes isolées

Lancer les lignes une par une. La touche **Q** interrompt la lecture et `-autoexit` ferme le lecteur en fin de piste.

```bash
# Chant
ffplay -nodisp -autoexit separated/htdemucs_6s/copper/vocals.wav
# Guitare
ffplay -nodisp -autoexit separated/htdemucs_6s/copper/guitar.wav
# Basse
ffplay -nodisp -autoexit separated/htdemucs_6s/copper/bass.wav
# Batterie
ffplay -nodisp -autoexit separated/htdemucs_6s/copper/drums.wav
```

Pour explorer aussi les deux sorties inutilisées par le transcripteur et revenir au mix original, voici trois écoutes complémentaires.

```bash
ffplay -nodisp -autoexit separated/htdemucs_6s/copper/piano.wav
ffplay -nodisp -autoexit separated/htdemucs_6s/copper/other.wav
ffplay -nodisp -autoexit inputs/copper.mp3
```

### 4. Transcrire une fois et comparer trois rendus

Le tempo a été fixé manuellement à **135 BPM**. Le premier appel lit les pistes séparées, produit la partition puis génère le rendu AWE32. La mention `stems` dans le terminal confirme la provenance des notes.

```bash
python chip.py -awe32 inputs/copper.mp3 \
    --stems separated/htdemucs_6s/copper \
    --bpm 135 -o out/copper-demucs-awe32

ffplay -nodisp -autoexit out/copper-demucs-awe32/song.wav
```

Les deux commandes suivantes réutilisent la même partition, sans relancer Demucs ni réanalyser le MP3.

```bash
python chip.py -snes out/copper-demucs-awe32/score.chip \
    -o out/copper-demucs-snes
python chip.py -opl3 out/copper-demucs-awe32/score.chip \
    -o out/copper-demucs-opl3
```

Pour écouter les deux variantes générées, lancer au choix l’une de ces commandes.

```bash
ffplay -nodisp -autoexit out/copper-demucs-snes/song.wav
ffplay -nodisp -autoexit out/copper-demucs-opl3/song.wav
```

| Fichier | Taille en octets |
| --- | ---: |
| MP3 d’origine | 8 977 524 |
| Partition `score.chip` | 8 834 |
| Export `song.mid` | 15 196 |
| Chaque rendu `song.wav` stéréo à 32 kHz | 28 347 844 |

Les trois profils ont produit les mêmes tailles de fichiers. La partition représente environ **0,098 %** du MP3, hors synthétiseur. Elle encode une interprétation musicale avec pertes. La qualité perçue des pistes isolées ne garantit pas la justesse des notes transcrites.

## Format Music IR

La version musicale décrit les événements. Le conteneur détermine comment ils sont stockés. Le lecteur accepte JSON, JSON gzip et CHP1 compact. Les trois versions musicales utilisent quatre listes d’événements `[début, durée, note MIDI]`.

| Champ | v1 classique | v2 par défaut |
| --- | --- | --- |
| version | 1 | 2 |
| unité temporelle | 4 cases par noire | ppq = 96 ticks par noire |
| bpm | Tempo global | Tempo global |
| samples16k | Durée en échantillons à 16 kHz | Identique |
| tracks | lead, bass, pulse, drums | Identique |
| annotations | key, chords | analysis = stereo ou stems |

À 120 BPM, l’événement v2 `[192, 48, 69]` joue un la 440 Hz de 1,00 à 1,25 seconde. La v3 reprend la grille v2 et ajoute le soliste, les vélocités et les courbes de hauteur. Elle permet des accords sur la piste guitare et des frappes simultanées en mode fidélité. Le nom du profil de rendu reste un choix du lecteur. Voir [Studio 0.3](#studio-03) et [Studio 0.4](#studio-04).

## Limites et validation

Le mode stéréo exploite le placement des instruments. Il ne garantit pas une voix isolée. Sur une source mono, la piste latérale est silencieuse. Les chœurs, guitares centrées et harmoniques de basse peuvent perturber le chant. Dans la v2, chaque piste est monophonique, une seule percussion est retenue par attaque et le tempo MIDI reste global. La tonalité et les accords sont disponibles uniquement en mode classique.

Le test `test_mix` superpose une mélodie de 32 notes, une basse, des impulsions et une guitare synthétique décentrée plus forte. À tempo fixé, la hauteur au milieu de chaque note est correcte 32 fois sur 32 en mode stéréo et 0 fois en mode classique dans l’environnement de développement. Ce cas construit pour tester le masquage stéréo ne mesure ni les fausses notes intermédiaires ni la fidélité sur des chansons réelles.

## Feuille de route

[Consulter la feuille de route complète](ROADMAP.md) · [Scénarios et choix de conception](docs/CHIP-STUDIO.md)

Les versions livrées restent utilisables depuis le terminal. La console reprend leurs sorties dans un mixeur graphique local.

- [x] **0.1 · Première écoute** — CLI, démo originale, analyse spectrale, quatre pistes, MIDI type 1, WAV, CHIP, comparaison locale et tests.
- [x] **0.1.1 · Profils** — NES, Game Boy et SNES, sorties distinctes et relecture des anciennes partitions.
- [x] **0.1.2 · Micro-informatique** — OPL3, Amiga et AWE32 avec timbres originaux, sans banque propriétaire.
- [x] **0.2 · Transcription** — Suivi harmonique, attaques, stéréo, import des pistes séparées, intégration Demucs expérimentale et partition v2.
- [x] **0.3 · Studio** — Expression, polyphonie, nouveaux solistes et arbitrage optionnel des hauteurs.
- [x] **0.4 · Rythme et taille** — Batterie polyphonique, basse, vélocités et conteneur compact sans perte.

- [x] **0.5 · Console** — Mixage temps réel de quatre pistes prérendues, sessions, import et export.

## Développement

```bash
python -m unittest -v
python demo.py
python chip.py demo.mp3
```

Les tests fabriquent un MP3 temporaire, contrôlent le tempo et les hauteurs, vérifient le silence, les entiers de longueur variable MIDI et la reproduction à l’octet près du WAV et du MIDI après suppression de la source dans le même environnement. Le script de démo refuse d’écraser un fichier existant.

Pour signaler un problème, indique la version de Python et de FFmpeg, la commande, le tempo estimé et le passage concerné. Pour toute contribution audio, utilise une création originale ou un extrait dont tu peux autoriser la redistribution.

## Expérience de suivi du chant sur Copper Bullets

Après le test Demucs sur GTX 1050, comparer deux transcriptions de la même voix. Le script optionnel `vocal.py` reprend la partition CHIP v2 déjà calculée et le WAV isolé. Il conserve la basse, la batterie, l’accompagnement et le tempo. Aucun téléchargement supplémentaire. L’analyse tourne sur CPU avec NumPy.

```bash
source .venv/bin/activate
python vocal.py out/copper-demucs-awe32/score.chip \
    separated/htdemucs_6s/copper/vocals.wav \
    --profile awe32 -o out/copper-yin
```

Écouter le même passage de 20 secondes en lançant les commandes séparément. La première ligne joue la voix de référence, la deuxième la mélodie synthétisée seule, puis viennent le mix précédent et le nouveau.

```bash
ffplay -nodisp -autoexit -ss 30 -t 20 separated/htdemucs_6s/copper/vocals.wav
ffplay -nodisp -autoexit -ss 30 -t 20 out/copper-yin/solo/song.wav
ffplay -nodisp -autoexit -ss 30 -t 20 out/copper-demucs-awe32/song.wav
ffplay -nodisp -autoexit -ss 30 -t 20 out/copper-yin/song.wav
```

Le suivi inspiré de YIN mesure la périodicité tous les 10 ms. Un lissage temporel limite les changements de note dus au vibrato. Les segments de moins de 60 ms sont écartés. Le mode reste expérimental et monophonique. Les chœurs, les glissandos et les syllabes rapides peuvent provoquer des erreurs. Le nombre de notes affiché sert au diagnostic et ne mesure pas la justesse. Les sorties de chaque essai remplacent celles du même dossier. L’ancienne partition est conservée dans son dossier d’origine.

### Comparer CREPE et YIN sur le chant isolé

Le mode neuronal optionnel utilise [torchcrepe](https://github.com/maxrmorrison/torchcrepe) et son modèle full. Il partage avec YIN la grille de 10 ms et le lissage final. Les trames silencieuses ou de périodicité inférieure à 0,30 sont écartées. YIN reste le choix par défaut.

Depuis l’environnement du test Demucs, avec PyTorch et torchaudio déjà installés, lancer les commandes suivantes. Le premier argument reprend la partition de référence et le dossier de sortie est distinct de celui de YIN.

```bash
source .venv/bin/activate
python -m pip install torchcrepe
python -m pip check
python vocal.py out/copper-demucs-awe32/score.chip \
    separated/htdemucs_6s/copper/vocals.wav \
    --tracker crepe --device cuda --batch-size 64 \
    --profile awe32 -o out/copper-crepe
```

En cas de mémoire insuffisante, essayer `--batch-size 16`, puis `--device cpu`. Le script recalcule YIN en mémoire et indique jusqu’à trois fenêtres de cinq secondes où les deux lignes chantées diffèrent le plus. Il compte uniquement les instants où les deux méthodes jouent une note. Un désaccord ne permet pas de désigner la méthode la plus juste.

Remplacer 30 par la seconde de départ indiquée dans le terminal. Écouter successivement la voix, le solo YIN du test précédent et le solo CREPE.

```bash
depart=30
for piste in separated/htdemucs_6s/copper/vocals.wav out/copper-yin/solo/song.wav out/copper-crepe/solo/song.wav
do
    echo "$piste"
    ffplay -nodisp -autoexit -ss "$depart" -t 5 "$piste"
done
ffplay -nodisp -autoexit out/copper-crepe/song.wav
```

Le rendu AWE32 conserve son timbre et les trois autres pistes. Le MIDI demande un son de synthétiseur (programme 80 en base zéro). Le timbre entendu dans un lecteur MIDI dépend de sa banque sonore. Les tests automatisés couvrent le traitement des prédictions et le routage avec un modèle simulé. La validation sur GPU et voix réelle reste à faire.

## Studio 0.3

Sur le Nitro GTX 1050, le test CREPE full sur CUDA (lot de 64) a pris 68,991 s pour Copper Bullets, commande complète comprise. YIN a produit 718 notes et CREPE 762. Les fenêtres de cinq secondes commençant à 80, 30 et 115 secondes présentent respectivement 1,29, 1,17 et 1,14 s de désaccords. Ces mesures ne déterminent pas quelle méthode chante juste.

### Premier essai sans installation supplémentaire

Reprendre la partition v2 du test CREPE ou remplacer copper-crepe par copper-yin. Demucs et CREPE ne sont pas relancés. Les deux WAV doivent provenir du même morceau et commencer au même instant que le mix.

```bash
source .venv/bin/activate
python studio.py out/copper-crepe/score.chip separated/htdemucs_6s/copper \
    --profile awe32 --lead flute -o out/studio-flute
ffplay -nodisp -autoexit out/studio-flute/song.wav
ffplay -nodisp -autoexit out/studio-flute/solo/song.wav
```

Choisir un nouveau répertoire pour chaque essai. Les instruments disponibles sont `flute`, `violin`, `sax` et `synth`. Le soliste est synthétisé par addition d’harmoniques dans les six profils. Le profil agit sur le reste de l’arrangement et les effets. Le MIDI demande le programme General MIDI correspondant au soliste.

- La piste vocale conserve les notes de départ. Le niveau du chant pilote leur vélocité. Les écarts de hauteur fiables relevés par YIN sont repris par points espacés de 30 ms, dans la limite de 150 cents. Les glissandos entre deux notes distinctes peuvent rester discontinus.
- Sur guitar.wav, le mode NumPy suit les pics persistants en limitant les harmoniques et les doublons. Quatre notes simultanées au maximum, durée minimale 90 ms. La piste précédente est conservée si rien ne passe les seuils. Les guitares saturées restent un cas difficile.
- Le format CHIP v3 conserve les événements v2 à 96 PPQ, autorise les notes superposées sur pulse et ajoute instrument et expression. Chaque entrée d’expression correspond à une note du chant et contient la vélocité puis les couples position relative en ticks et écart en cents. Le MIDI fixe la plage de pitch bend à deux demi-tons et recentre le canal entre les notes.
- Relire avec `python chip.py -snes out/studio-flute/score.chip -o out/studio-snes`. Les anciens fichiers restent lisibles. Studio prend une v2 en entrée pour garder une référence stable.

### Guitare avec Basic Pitch en option

Prévoir Python 3.11 dans un environnement distinct du Python 3.12 de Demucs. [Basic Pitch](https://github.com/spotify/basic-pitch) est appelé dans un sous-processus. Cette option remplace le détecteur NumPy.

```bash
python3.11 -m venv .venv-basic
.venv-basic/bin/python -m pip install basic-pitch
python studio.py out/copper-crepe/score.chip separated/htdemucs_6s/copper \
    --basic-python .venv-basic/bin/python --lead flute -o out/studio-basic
```

### Comparaison assistée avec Qwen en option

Avec un serveur de chat compatible OpenAI déjà lancé, remplacer le nom du modèle par son identifiant réel. Le serveur par défaut est local. Pour LiteLLM, préciser `--url` avec la racine finissant par /v1 et définir CHIP_API_KEY si nécessaire.

```bash
python studio.py out/copper-crepe/score.chip separated/htdemucs_6s/copper \
    --alternate out/copper-yin/score.chip --model qwen \
    --url http://127.0.0.1:8080/v1 --lead flute -o out/studio-qwen
```

Le serveur reçoit uniquement des groupes de notes et leurs voisines. Pour chaque désaccord couvrant au moins 65 % de la note de départ, il peut conserver sa hauteur ou choisir celle de l’autre transcription. Une réponse JSON invalide interrompt la conversion. Le journal changes.json contient les triplets indice, ancienne note et nouvelle note. Les changements ne sont pas des corrections certifiées. Comparer à l’oreille avec le premier essai.

Validation sur données synthétiques pour la polyphonie, les nuances, le MIDI, la relecture et les six profils. Le serveur de test est simulé. Basic Pitch et un vrai serveur Qwen restent à évaluer sur les pistes Demucs.

## Studio 0.3.1 — fidélité de la guitare

Le test initial de Copper Bullets sur le Nitro a produit 2 569 notes de guitare pour chacun des quatre solistes. Ce décompte sert de repère. Il ne mesure pas la justesse.

Pour comparer avec la flûte de Studio 0.3, conserver la même partition CREPE, le même soliste et le même profil. Cette commande réutilise les WAV Demucs et fonctionne sur CPU sans modèle supplémentaire ni serveur.

```bash
source .venv/bin/activate
python studio.py out/copper-crepe/score.chip separated/htdemucs_6s/copper \
    --profile awe32 --lead flute --faithful -o out/copper-fidele
ffplay -nodisp -autoexit out/copper-fidele/song.wav
```

Pour isoler la cause d’une différence, comparer dix secondes de guitare, puis les deux mix. Modifier la position de départ pour retrouver un passage particulier.

```bash
depart=30
for piste in separated/htdemucs_6s/copper/guitar.wav out/copper-fidele/guitar/song.wav out/studio-flute/song.wav out/copper-fidele/song.wav
do
    echo "$piste"
    ffplay -nodisp -autoexit -ss "$depart" -t 10 "$piste"
done
```

Le mode expérimental examine les pics des graves vers les aigus et attribue les multiples de fréquence à leur fondamentale. Il peut relier jusqu’à 60 ms de masquage si la note reste partiellement présente. Une attaque répétée après une forte baisse peut redéclencher la note. Le profil AWE32 ajoute une tenue plus longue et une saturation douce. Les variations de hauteur vocales isolées de plus de 60 cents qui reviennent rapidement près de leur point de départ sont lissées. La piste vocale seule reste disponible dans `solo/song.wav`.

Sur un signal à 110 Hz contenant des harmoniques plus fortes à 220 et 330 Hz, le mode initial écrit trois notes MIDI (45, 57, 64). Le nouveau conserve uniquement 45. Un accord synthétique de do majeur conserve ses trois notes. Une vraie octave doublée peut en revanche être confondue avec une harmonique. Écouter les deux versions avant de choisir. Omettre `--faithful` pour retrouver le comportement précédent. Avec `--basic-python`, Basic Pitch conserve la priorité pour la détection. La commande ci-dessus n’appelle aucun LLM.

## Studio 0.4

Deux options indépendantes, sans nouvelle dépendance. Utiliser des dossiers distincts pour comparer les rendus. Les exemples reprennent les pistes Demucs et la partition CREPE v2 de Kerosene. Aucun LLM requis.

| Option | Effet |
| --- | --- |
| `--fidelity` dans studio.py | Inclut `--faithful`, relit bass.wav et drums.wav, ajuste les vélocités et exporte aussi les deux instruments seuls |
| `--max-compression` dans studio.py ou chip.py | Choisit le plus petit fichier CHIP parmi trois encodages de la même partition, sans modifier les notes |

### Fidélité seule

```bash
python studio.py out/kerosene-crepe/score.chip separated/htdemucs_6s/kerosene \
    --profile awe32 --lead flute --fidelity -o out/kerosene-hifi
ffplay -nodisp -autoexit out/kerosene-hifi/song.wav
ffplay -nodisp -autoexit out/kerosene-hifi/drums/song.wav
ffplay -nodisp -autoexit out/kerosene-hifi/bass/song.wav
```

La basse est suivie sur une fenêtre de 192 ms, avec prise en compte des harmoniques et des variations de volume. La batterie est analysée toutes les 10 ms. Trois familles de frappes peuvent se superposer. La classification distingue grosse caisse, caisse claire, deux toms, charlestons ouvert et fermé et crash. Les sons proches peuvent être confondus. La vélocité pilote le rendu et le MIDI. Le tempo MIDI reste global. Le mode antérieur `--faithful` conserve sa batterie et sa basse.

### Compression seule sur une partition existante

```bash
python chip.py -awe32 out/kerosene-fidele/score.chip \
    --max-compression -o out/kerosene-mini
cmp out/kerosene-fidele/song.wav out/kerosene-mini/song.wav
cmp out/kerosene-fidele/song.mid out/kerosene-mini/song.mid
```

Les commandes cmp restent silencieuses en cas d’identité. Utiliser le même profil et le même environnement. La compression concerne uniquement score.chip. Pour transporter le morceau, ce fichier et un lecteur compatible suffisent. Le WAV et les fichiers de travail restent volumineux.

### Les deux ensemble

```bash
python studio.py out/kerosene-crepe/score.chip separated/htdemucs_6s/kerosene \
    --profile awe32 --lead flute --fidelity --max-compression -o out/kerosene-both
python chip.py -snes out/kerosene-both/score.chip -o out/kerosene-both-snes
```

La console affiche la taille gzip de référence et la taille retenue pour chaque partition. Comparer les tailles à partition identique. Un arrangement plus riche peut nécessiter plus d’octets.

### Encodage et mesures

Le lecteur 0.4 accepte les anciennes partitions. Le nouveau conteneur CHP1 regroupe dates relatives, durées et notes par colonnes, avec entiers de taille variable et encodage signé des écarts de hauteur. L’encodeur compare zlib et LZMA à la version JSON gzip et vérifie la partition après décodage. Si gzip gagne, il est conservé. Pour revenir au gzip standard, relire la partition avec chip.py sans option de compression vers un autre dossier. Utiliser la version 0.4 pour restituer les vélocités et les nouveaux sons.

| Partition testée | JSON gzip | Minimum retenu |
| --- | ---: | ---: |
| Démo v1 | 842 octets | 240 octets |
| Copper Bullets v2 stéréo | 9 017 octets | 3 749 octets |
| Sinister Smiles v2 stéréo | 10 712 octets | 4 481 octets |

Ces mesures portent sur les partitions historiques sans Demucs. Les mesures Studio suivantes proviennent du test sur le Nitro. La conversion initiale de l’audio vers les notes reste une réinterprétation avec pertes.

### Kerosene sur le Nitro — 0.4.0

Test sur Core i5-8300H et GTX 1050 4 Go, 80 BPM, AWE32 et flûte. La commande de recompression avec rendu a pris 9,284 s. Le traitement Studio combiné a pris 38,248 s à partir des pistes Demucs et de la partition CREPE déjà disponibles. Ces deux temps couvrent des opérations différentes.

| Piste isolée | Événements | CHIP compact en octets |
| --- | ---: | ---: |
| Chant | 470 | 4 333 |
| Guitare | 1 437 | 2 889 |
| Basse | 343 | 1 281 |
| Batterie | 1 522 | 3 065 |
| Mix complet | 3 772 | 10 725 |

Les fichiers isolés totalisent 11 568 octets. Encoder le tout ensemble économise 843 octets. Les tailles des solos incluent leurs propres métadonnées et ne constituent donc pas une ventilation exacte du fichier commun. Le mode miniature de l’arrangement précédent atteint 7 817 octets, soit environ 304 bits de partition par seconde. Ces mesures excluent le lecteur et ses ressources.
