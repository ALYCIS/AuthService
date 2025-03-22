# Déploiement avec Traefik

Ce dossier contient les fichiers nécessaires pour déployer le service d'authentification avec Traefik comme reverse proxy.

## Prérequis

- Docker et Docker Swarm initialisé sur votre serveur
- Réseau Traefik déjà configuré (`traefik-public`)
- Un domaine pointant vers votre serveur (configuré pour `auth.appsolutions224.com`)

## Configuration

Le fichier `docker-compose.yml` est configuré pour:

1. Déployer le service d'authentification avec l'image `alycisse/auth-service:latest`
2. Exposer le port 8000 du conteneur sur le port 8001 de l'hôte
3. Configurer des volumes pour les logs et les fichiers Excel
4. Définir des variables d'environnement essentielles
5. Configurer Traefik pour:
   - Activer HTTPS avec Let's Encrypt
   - Appliquer des en-têtes de sécurité
   - Limiter le taux de requêtes
   - Activer la compression

## Utilisation du Makefile

Un Makefile est fourni pour simplifier les opérations de déploiement et de maintenance. Voici les commandes disponibles:

```bash
# Afficher l'aide
make help

# Construire l'image Docker
make build

# Pousser l'image vers Docker Hub
make push

# Déployer le stack sur Docker Swarm
make deploy

# Supprimer le stack et nettoyer les ressources
make clean

# Afficher les logs du service
make logs

# Exécuter le conteneur en local pour les tests
make run-local

# Arrêter le conteneur local
make stop-local

# Exécuter les tests sur le conteneur local
make test-local
```

### Tests locaux avec Docker

Pour tester l'application localement avant de la déployer en production avec Traefik, vous pouvez utiliser les commandes suivantes :

```bash
# Démarrer le conteneur en local sur le port 8001
make run-local

# Tester automatiquement l'API
make test-local

# Arrêter et supprimer le conteneur local
make stop-local
```

Le conteneur local sera accessible à l'adresse `http://localhost:8002` et utilisera les mêmes volumes que la version de production :
- `shared-excel-files` pour les fichiers Excel
- `auth-logs` pour les logs

## Déploiement manuel

Si vous préférez ne pas utiliser le Makefile, vous pouvez déployer le service manuellement:

```bash
docker stack deploy -c docker-compose.yml auth-stack
```

Pour vérifier l'état du déploiement:

```bash
docker stack ps auth-stack
```

## Particularités techniques

### Utilisation de uv

Le Dockerfile utilise [uv](https://github.com/astral-sh/uv) au lieu de pip pour l'installation des dépendances Python. uv est un gestionnaire de paquets Python ultra-rapide qui offre plusieurs avantages:

- Installation des dépendances beaucoup plus rapide
- Meilleure résolution des dépendances
- Utilisation du fichier `uv.lock` pour garantir des installations cohérentes

### Fichiers inclus dans l'image Docker

L'image Docker inclut l'intégralité du contenu du projet AuthService, à l'exception des fichiers et dossiers suivants qui sont automatiquement exclus :

- Dossiers de contrôle de version (`.git`)
- Environnements virtuels (`.venv`)
- Fichiers de cache Python (`__pycache__`, `*.pyc`, `*.pyo`)
- Dossiers de build et de distribution (`build/`, `dist/`, `*.egg-info`)
- Dossiers spécifiques à l'IDE (`.idea`)

Cette approche garantit que tous les fichiers nécessaires au fonctionnement de l'application sont inclus dans l'image, y compris :
- La base de données SQLite
- Les fichiers de configuration
- Les fichiers statiques
- La documentation
- Les tests

### Sécurité du conteneur

L'image Docker est configurée pour s'exécuter avec un utilisateur non-root (`authuser`) afin d'améliorer la sécurité du conteneur. Cela réduit les risques en cas de compromission de l'application, car l'utilisateur du conteneur a des privilèges limités sur le système hôte.

Mesures de sécurité implémentées :
- Création d'un utilisateur dédié `authuser` avec des privilèges limités
- Attribution des permissions appropriées sur les répertoires de travail
- Exécution de l'application avec l'utilisateur non-root

### Volumes

- `auth-logs`: Stocke les fichiers de logs
- `shared-excel-files` (nom externe de `auth-excel-files`): Volume partagé qui stocke les fichiers Excel utilisés pour les pièces jointes d'emails. Ce volume est configuré comme externe pour permettre à d'autres applications d'accéder aux mêmes fichiers Excel.

## Middlewares Traefik

Le déploiement utilise plusieurs middlewares Traefik:
- `auth-secure-headers`: Configure des en-têtes de sécurité HTTP
- `auth-rate-limit`: Limite le nombre de requêtes
- `auth-compress`: Active la compression des réponses

## Personnalisation

Vous pouvez modifier les paramètres selon vos besoins:
- Ajuster les limites de ressources CPU/mémoire
- Modifier le nombre de répliques
- Ajouter des middlewares supplémentaires comme l'authentification basique ou le filtrage par IP
