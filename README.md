# Hackathon-2026-EDF

Prototype de visualisation dynamique et temporelle du réseau HTB corse : l'état du réseau à une date et une heure données, en historique ou en prévisionnel. Les données du dépôt sont anonymisées.

## Installation

Prérequis : Python 3.11 ou plus récent, et Git. Le prototype fonctionne hors ligne une fois installé.

### 1. Récupérer le dépôt

```bash
git clone <url-du-depot>
cd Hackathon-2026-EDF
```

### 2. Créer l'environnement virtuel et installer les dépendances

macOS et Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows (PowerShell) :

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Si PowerShell refuse d'exécuter le script d'activation, lancer une fois `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3. Vérifier l'installation

Avec l'environnement virtuel activé :

```bash
python scripts/check_install.py
```

Le script affiche le système, la version de Python, les dépendances installées par rapport à `requirements.txt`, la présence de la configuration et du jeu de démo, vérifie qu'aucune donnée réelle ni document EDF (`data/raw/`, `.xlsx`, `.docx`) n'est suivi par Git, puis lance les tests. Il se termine par « Installation complète. » si tout est bon. Option `--no-tests` pour sauter les tests.

En cas d'échec :

| Message | Correction |
|---|---|
| `absent (attendu X)` | L'environnement virtuel n'est pas activé, ou `pip install -r requirements.txt` n'a pas été lancé. |
| `X installé, Y attendu` | `python -m pip install -r requirements.txt` pour remettre les versions figées. |
| `Python … minimum requis` | Installer Python 3.11 ou plus récent, puis recréer `.venv`. |
| `Données sensibles hors de Git` en échec | Des données réelles ou des documents EDF sont suivis par Git : `git rm --cached <fichier>` pour chaque fichier listé, et prévenir l'équipe. |

## Données

- `data/demo/` : jeu de démonstration anonymisé, versionné, produit par `scripts/make_demo.py`.
- `data/raw/` : données réelles, uniquement en local, jamais committées.

## Paramétrage

Les chemins et paramètres sont dans `config/config.yaml`, modifiable sans toucher au code.
