# Traduction Française — Persona 5: The Phantom X (P5X)

Projet communautaire de traduction française pour **Persona 5: The Phantom X** sur PC (via BepInEx + XUnity.AutoTranslator).

> **Jouer en français :** utilisez **[P5XfrLauncher](https://github.com/Garloulou/P5XfrLauncher)** (installation BepInEx en 1 clic et mises à jour automatiques depuis les Releases de ce dépôt).

---

## Structure du dépôt

```text
├── .github/workflows/
│   ├── ci.yml                  # Validation et tests sur chaque PR
│   └── release.yml             # Build translation.zip + SHA-256 sur tag v*
├── data/
│   ├── regex/dynamic_rules.txt # Règles regex XUnity
│   └── strings/                # Source unique des traductions (JSON par domaine)
├── src/
│   ├── p5x_fr/                 # Moteur de validation, compilation et release (stdlib Python)
│   └── atelier/                # Interface graphique Tkinter
├── tests/                      # Tests unitaires (unittest)
├── docs/                       # Glossaire, guides et changelog
└── lancer_atelier.bat          # Lanceur Windows de l'atelier
```

---

## Contribuer

Prérequis : **Python 3.11+** (aucune dépendance externe requise).

### Via l'atelier graphique (Windows)
1. Clonez le dépôt puis double-cliquez sur `lancer_atelier.bat`.
2. Traduisez les entrées et cliquez sur **Injecter dans le jeu** pour tester en direct (`Alt + R` en jeu).

### Via les fichiers JSON ou la CLI
Les fichiers de `data/strings/` sont la source unique : aucune clé n'est dupliquée entre domaines, et la CI vérifie chaque PR.

```bash
# Valider les JSON, balises Unity, variables ($1, {{A}}) et conflits
PYTHONPATH=src python -m p5x_fr validate

# Compiler les modules XUnity dans ./build
PYTHONPATH=src python -m p5x_fr build

# Déployer directement dans le dossier du jeu
PYTHONPATH=src python -m p5x_fr deploy --game-dir "C:\Chemin\vers\P5X\client\pc"

# Générer le pack P5XfrLauncher (dist/translation.zip + RELEASE_NOTES.md)
PYTHONPATH=src python -m p5x_fr release 1.1.3

# Statistiques et recherche
PYTHONPATH=src python -m p5x_fr stats
PYTHONPATH=src python -m p5x_fr search "Highlight"
```

### Tests
```bash
python -m unittest discover -s tests -v
```

---

## Règles de traduction

* **Terminologie :** respectez le [Glossaire Officiel P5 FR](docs/Glossaire_Officiel_P5_FR.md) (`HP` → `PV`, `SP` → `PC`, `Highlight` → `Highlight`, etc.).
* **Balises et variables :** conservez intactes les balises Unity (`<color=...>`, `</color>`, `<size=...>`) ainsi que `$1`, `$2`, `{{A}}`, `\n`.
* **Interface :** dans P5X, plusieurs conteneurs (cartes de révélation, infobulles) ont une hauteur fixe de 2 lignes — privilégiez des formulations concises.
* Pour plus de détails, consultez le [Guide du traducteur](docs/GUIDE_DU_TRADUCTEUR.md).
