# Voting App

## Plateforme web de sondages avec Django et MongoDB

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-3.x%2B-092E20.svg?logo=django&logoColor=white)](https://www.djangoproject.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Local-47A248.svg?logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3.svg?logo=bootstrap&logoColor=white)](https://getbootstrap.com/)
[![Status](https://img.shields.io/badge/Status-Prototype-success.svg)]()

**Voting App** est une application web de création, de gestion et de participation à des sondages. Elle propose une interface sombre de style terminal, un espace utilisateur et un centre de contrôle réservé aux administrateurs.

Le projet utilise Django pour le serveur web, les sessions, les messages et les migrations internes, tandis que les données métier sont stockées dans MongoDB via PyMongo.

## Fonctionnalités

### Utilisateurs

- Création d'un compte avec nom d'utilisateur, mot de passe et rôle.
- Connexion avec un nom d'utilisateur ou une adresse email.
- Déconnexion et destruction de la session courante.
- Accès au tableau de bord et à la liste des sondages.
- Consultation du détail d'un sondage et sélection d'une réponse.
- Consultation des résultats avec nombre de votes et pourcentage par option.
- Consultation de l'historique personnel des votes.
- Réinitialisation du mot de passe avec un code temporaire à six chiffres valable 15 minutes en environnement de développement.

### Administrateurs

- Accès protégé au centre de commande.
- Création d'un sondage avec titre, description et options dynamiques.
- Modification du titre et de la description d'un sondage.
- Ajout d'options après la création.
- Ouverture ou fermeture d'un sondage.
- Suppression d'un sondage, de ses options et de ses votes associés.
- Consultation des statistiques globales et détaillées.
- Visualisation de la participation sous forme de graphique avec Chart.js.
- Identification des utilisateurs ayant voté ou n'ayant pas encore participé.

## Architecture

```mermaid
flowchart TD
    U[Utilisateur] -->|Navigateur web| D[Django]
    A[Administrateur] -->|Navigateur web| D

    D --> S[(SQLite)]
    D --> M[(MongoDB)]

    M --> C1[utilisateurs]
    M --> C2[sondages]
    M --> C3[options]
    M --> C4[votes]
    M --> C5[password_resets]

    D --> T[Templates Django]
    T --> B[Bootstrap 5 et interface V-CORE]
    T --> CH[Chart.js pour les statistiques]
```

### Répartition des données

| Stockage | Utilisation |
| --- | --- |
| **MongoDB** | Utilisateurs, sondages, options, votes et demandes de réinitialisation |
| **SQLite** | Sessions Django et tables internes créées par les migrations |

Les collections MongoDB utilisées par l'application sont :

- `utilisateurs` : identifiant, email, mot de passe, rôle et date de création ;
- `sondages` : titre, description, statut, créateur et date de création ;
- `options` : texte de l'option, sondage associé et compteur de votes ;
- `votes` : utilisateur, sondage, option et date du vote ;
- `password_resets` : code temporaire, expiration et état d'utilisation.

## Parcours principaux

```mermaid
sequenceDiagram
    actor Utilisateur
    participant App as Django
    participant Mongo as MongoDB

    Utilisateur->>App: Connexion
    App->>Mongo: Recherche username ou email
    Mongo-->>App: Profil et rôle
    App-->>Utilisateur: Dashboard ou centre admin

    Utilisateur->>App: Sélection d'une option
    App->>Mongo: Insère le vote
    App->>Mongo: Incrémente le compteur de l'option
    App-->>Utilisateur: Confirmation et résultats
```

## Structure du projet

```text
voting_app/
├── manage.py                         # Point d'entrée Django
├── db.sqlite3                        # Base SQLite locale pour les sessions
├── core/
│   ├── views.py                      # Authentification, votes et administration
│   ├── admin.py                      # Configuration de l'admin Django
│   ├── apps.py                       # Configuration de l'application core
│   ├── tests.py                      # Point d'extension des tests Django
│   ├── migrations/                   # Migrations SQLite/Django
│   ├── management/commands/
│   │   └── set_admin.py              # Création ou mise à jour d'un admin MongoDB
│   └── templates/                    # Interfaces HTML Django
└── voting_app/
    ├── settings.py                   # Configuration Django, SQLite et MongoDB
    ├── urls.py                       # Routes de l'application
    ├── asgi.py                       # Entrée ASGI
    └── wsgi.py                       # Entrée WSGI
```

## Prérequis

- Python 3.9 ou version ultérieure ;
- MongoDB Community Server démarré localement sur `mongodb://localhost:27017/` ;
- `pip` et `venv` ;
- Windows, Linux ou macOS.

## Installation locale

Depuis le dossier qui contient `manage.py` :

### Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install django pymongo
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install django pymongo
```

Vérifiez ensuite que MongoDB fonctionne, puis initialisez les tables Django :

```bash
python manage.py migrate
```

## Créer un administrateur de développement

La commande personnalisée suivante crée ou met à jour le compte administrateur défini dans `core/management/commands/set_admin.py` :

```bash
python manage.py set_admin
```

La commande actuelle utilise des identifiants de démonstration codés dans le source. Ils doivent impérativement être remplacés par une configuration sécurisée avant tout déploiement.

## Lancer l'application

```bash
python manage.py runserver
```

Ouvrez ensuite [http://127.0.0.1:8000/](http://127.0.0.1:8000/) dans votre navigateur. La page d'accueil redirige vers l'écran de connexion.

## Routes principales

| Route | Accès | Fonction |
| --- | --- | --- |
| `/register/` | Public | Création de compte |
| `/login/` | Public | Connexion |
| `/logout/` | Connecté | Déconnexion |
| `/dashboard/` | Application | Tableau de bord |
| `/polls/` | Application | Liste des sondages |
| `/poll/<poll_id>/` | Application | Détail et vote |
| `/poll/<poll_id>/results/` | Application | Résultats d'un sondage |
| `/my-votes/` | Connecté | Historique des votes |
| `/admin/polls/` | Administrateur | Gestion des sondages |
| `/admin/poll/create/` | Administrateur | Création d'un sondage |
| `/admin/poll/<poll_id>/edit/` | Administrateur | Modification et ajout d'options |
| `/admin/poll/<poll_id>/stats/` | Administrateur | Statistiques et participation |
| `/forgot-password/` | Public | Génération d'un code de réinitialisation |
| `/reset-password/` | Public | Réinitialisation du mot de passe |

## Tests et vérifications

Le projet contient le point de départ des tests Django dans `core/tests.py`. Les commandes usuelles sont :

```bash
python manage.py check
python manage.py test
```

Pour ajouter des tests, les scénarios prioritaires sont l'inscription, la connexion, la protection des routes administrateur, la création d'un vote et le calcul des résultats.

## Sécurité et limites actuelles

Cette version est adaptée à un projet académique ou à une démonstration locale. Avant une mise en production, il est nécessaire de :

- stocker les mots de passe avec un hachage sécurisé, par exemple `make_password` et `check_password` ;
- déplacer `SECRET_KEY`, l'URI MongoDB et les identifiants dans des variables d'environnement ;
- désactiver `DEBUG` et configurer `ALLOWED_HOSTS` ;
- remplacer le code de réinitialisation affiché dans l'interface et écrit dans les logs par un vrai service d'envoi ;
- ajouter des contrôles d'accès et des validations métier sur les votes ;
- empêcher le double vote par utilisateur et par sondage avec une contrainte ou une vérification atomique ;
- protéger les opérations sensibles par des requêtes POST et une validation CSRF complète ;
- ajouter des index MongoDB sur `username`, `email`, `sondage_id` et `utilisateur_id` ;
- définir des versions figées dans un fichier `requirements.txt`.

## Technologies

| Domaine | Technologies |
| --- | --- |
| Backend | Python, Django |
| Base métier | MongoDB, PyMongo |
| Sessions et migrations Django | SQLite |
| Interface | Django Templates, Bootstrap 5.3, CSS personnalisé |
| Visualisation | Chart.js |
| Polices | Google Fonts : Archivo Black, Fira Code et Outfit |

## Licence

Aucune licence open source n'est actuellement définie dans le projet. Ajoutez un fichier `LICENSE` avant toute redistribution publique.

## Auteur
El Boudounti Marwan , 
Projet académique de plateforme de sondages avec Django et MongoDB.
