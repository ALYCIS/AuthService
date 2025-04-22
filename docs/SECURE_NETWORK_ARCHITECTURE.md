# Architecture Réseau Sécurisée

## Vue d'ensemble

L'architecture réseau de l'AuthService est conçue selon le principe de défense en profondeur, avec une séparation claire entre les réseaux publics et internes. Cette approche garantit une sécurité maximale pour les services sensibles tout en maintenant l'accessibilité nécessaire.

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Internet                                    │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       Traefik (Reverse Proxy)                       │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    Réseau Public (traefik-public)                   │
└───┬───────────────────────────┬───────────────────────────┬─────────┘
    │                           │                           │
    ▼                           ▼                           ▼
┌─────────────┐        ┌────────────────┐         ┌──────────────────┐
│ Application │        │ Vault (Port 7200)│        │ Autres services  │
│    Web      │        │ Sans cert client │        │    publics       │
└─────────────┘        └────────┬─────────┘        └──────────────────┘
                               │
                               │
┌──────────────────────────────┼──────────────────────────────────────┐
│                              │                                      │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │            Réseau Interne Vault (vault-internal)            │    │
│  └────────────┬──────────────────────────────────┬─────────────┘    │
│               │                                  │                   │
│               ▼                                  ▼                   │
│     ┌──────────────────┐               ┌──────────────────┐         │
│     │ Vault (Port 7201)│               │  Applications    │         │
│     │ Cert client      │◄──────TLS─────┤  internes avec   │         │
│     │ obligatoire      │               │  certificats     │         │
│     └──────────────────┘               └──────────────────┘         │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐    │
│  │            Réseau Interne Redis (redis-network)             │    │
│  └────────────┬──────────────────────────────────┬─────────────┘    │
│               │                                  │                   │
│               ▼                                  ▼                   │
│     ┌──────────────────┐               ┌──────────────────┐         │
│     │ Redis            │               │  Applications    │         │
│     │ TLS uniquement   │◄──────TLS─────┤  internes avec   │         │
│     │ Cert obligatoire │               │  certificats     │         │
│     └──────────────────┘               └──────────────────┘         │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## Composants clés

### 1. Réseaux

| Réseau | Type | Fonction | Sécurité |
|--------|------|----------|----------|
| `traefik-public` | Overlay externe | Accès aux services publics | TLS standard |
| `vault-internal` | Overlay interne | Communications sécurisées avec Vault | TLS mutuel + Réseau isolé |
| `redis-network` | Overlay interne | Communications sécurisées avec Redis | TLS mutuel + Réseau isolé |

### 2. Services

#### Vault
- **Interface publique** (port 7200)
  - Accessible via Traefik
  - TLS standard (sans certificat client obligatoire)
  - Pour l'interface d'administration

- **Interface interne** (port 7201)
  - Accessible uniquement sur le réseau interne
  - TLS mutuel (certificat client obligatoire)
  - Pour les communications sécurisées entre services

#### Redis
- **Interface unique** (port 6379)
  - Accessible uniquement sur le réseau interne
  - TLS mutuel (certificat client obligatoire)
  - Redis-cli désactivé pour renforcer la sécurité

## Flux de communication

### Accès administratif à Vault
1. L'administrateur se connecte via HTTPS à Traefik
2. Traefik route la demande vers Vault sur le port 7200
3. Vault authentifie l'administrateur via ses mécanismes internes

### Communication service-to-service
1. Le service se connecte directement à Vault sur le port 7201 via le réseau interne
2. Le service présente son certificat client pour l'authentification mutuelle
3. Vault vérifie le certificat client avant d'autoriser la connexion

### Accès à Redis
1. Le service se connecte à Redis via le réseau interne
2. Le service présente son certificat client pour l'authentification mutuelle
3. Redis vérifie le certificat client avant d'autoriser la connexion

## Avantages de cette architecture

1. **Défense en profondeur** : Plusieurs couches de sécurité (réseau, TLS, authentification)
2. **Isolation** : Les services sensibles sont isolés sur des réseaux internes
3. **Authentification forte** : TLS mutuel pour toutes les communications internes
4. **Flexibilité** : Interface d'administration accessible tout en maintenant la sécurité
5. **Performance** : Communications directes sur réseaux optimisés

## Certificats

Les certificats sont générés avec des noms alternatifs spécifiques pour chaque contexte :

- **Vault public** : `vault.appsolutions224.com`, `vault`, `localhost`
- **Vault interne** : `vault.internal`, `vault`, `localhost`, sous-réseau `10.10.20.0/24`
- **Redis** : `redis-service.internal`, `redis-service`, `localhost`, sous-réseau `10.10.30.0/24`
