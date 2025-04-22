#!/usr/bin/env python3
"""
Client Vault pour AuthService

Ce script permet de gérer les secrets dans HashiCorp Vault de manière structurée
par composants (redis, auth-api, etc.) avec une hiérarchie claire.
"""

import argparse
import json
import os
import sys
from typing import Dict, List, Optional, Any, Union

import hvac
from hvac.exceptions import InvalidPath


class VaultClient:
    """Client pour interagir avec HashiCorp Vault de manière structurée et automatisée."""

    def __init__(self, url: str = None, token: str = None, mount_point: str = None, 
                 component_name: str = None, env: str = None, verify: str = None):
        """
        Initialise le client Vault avec auto-détection.
        
        Args:
            url: URL de l'API Vault (par défaut: VAULT_ADDR dans l'environnement)
            token: Token d'authentification (par défaut: VAULT_TOKEN dans l'environnement)
            mount_point: Point de montage du moteur de secrets KV (par défaut: basé sur l'environnement)
            component_name: Nom du composant (ex: 'redis', 'auth-api')
            env: Environnement (dev, test, prod) - détecté automatiquement si None
            verify: Chemin vers le certificat CA pour vérifier le serveur Vault (par défaut: VAULT_CACERT)
                   Si None, la vérification TLS est activée avec les certificats système
                   Si False, la vérification TLS est désactivée (non recommandé en production)
        """
        # Détecter l'environnement si non spécifié
        self.env = env or os.environ.get('ENV', 'dev')
        
        # Déterminer le point de montage en fonction de l'environnement si non spécifié
        self.mount_point = mount_point
        if not self.mount_point:
            self.mount_point = f"{self.env}-secrets" if self.env != 'prod' else "secrets"
        
        # URL de l'API Vault
        self.url = url or os.environ.get('VAULT_ADDR', 'http://127.0.0.1:8200')
        
        # Token d'authentification (avec auto-détection)
        self.token = token
        if not self.token:
            # Essayer de charger depuis une variable d'environnement
            self.token = os.environ.get('VAULT_TOKEN')
            
            # Sinon, essayer de charger depuis un fichier
            if not self.token:
                token_file = os.environ.get('VAULT_TOKEN_FILE', '/run/secrets/vault_token')
                if os.path.exists(token_file):
                    with open(token_file, 'r') as f:
                        self.token = f.read().strip()
        
        # Vérifier si on a un token
        if not self.token:
            print("⚠️ Aucun token Vault trouvé. Utilisez --token ou définissez VAULT_TOKEN")
            sys.exit(1)
        
        # Stocker le composant pour préfixer les chemins
        self.component_name = component_name
        
        # Configuration de la vérification TLS
        if verify is None:
            # Si non spécifié, utiliser VAULT_CACERT ou les certificats système
            verify = os.environ.get('VAULT_CACERT', True)
        
        # Initialiser le client hvac avec la configuration TLS
        self.client = hvac.Client(url=self.url, token=self.token, verify=verify)
        
        # Vérifier la connexion
        try:
            if not self.client.is_authenticated():
                print("❌ Échec d'authentification avec le token fourni")
                sys.exit(1)
        except Exception as e:
            print(f"❌ Erreur de connexion à Vault: {e}")
            sys.exit(1)
    
    def _get_component_path(self, path: str) -> str:
        """Préfixe le chemin avec le composant si nécessaire."""
        if self.component_name and not path.startswith(f"{self.component_name}/"):
            return f"{self.component_name}/{path}"
        return path

    def get_secret(self, path: str, key: Optional[str] = None) -> Union[Dict[str, Any], Any, None]:
        """
        Récupère un secret depuis Vault.
        
        Args:
            path: Chemin du secret (ex: 'redis/auth')
            key: Clé spécifique à récupérer (optionnel)
            
        Returns:
            Le secret complet (dict) ou la valeur spécifique si key est fourni
        """
        # Appliquer le préfixe de composant si nécessaire
        path = self._get_component_path(path)
        
        try:
            # Préfixer avec le point de montage et data/ si nécessaire
            data_path = f"{self.mount_point}/data/"
            if not path.startswith(data_path):
                full_path = f"{data_path}{path}"
            else:
                full_path = path

            response = self.client.secrets.kv.v2.read_secret_version(
                path=full_path.replace(data_path, ''),
                mount_point=self.mount_point
            )

            if not response or 'data' not in response or 'data' not in response['data']:
                print(f"❌ Aucune donnée trouvée pour {path}")
                return None

            data = response['data']['data']

            if key:
                if key in data:
                    return data[key]
                else:
                    print(f"❌ Clé '{key}' non trouvée dans {path}")
                    return None

            return data

        except InvalidPath:
            print(f"❌ Chemin '{path}' non trouvé dans Vault")
            return None
        except Exception as e:
            print(f"❌ Erreur lors de la récupération du secret '{path}': {e}")
            return None

    def put_secret(self, path: str, data: Dict[str, Any]) -> bool:
        """
        Stocke un secret dans Vault.
        
        Args:
            path: Chemin du secret (ex: 'redis/auth')
            data: Données à stocker
            
        Returns:
            True si succès, False sinon
        """
        # Appliquer le préfixe de composant si nécessaire
        path = self._get_component_path(path)
        
        try:
            # Préfixer avec le point de montage si nécessaire
            mount_path = f"{self.mount_point}/"
            if not path.startswith(mount_path):
                full_path = f"{mount_path}{path}"
            else:
                full_path = path

            self.client.secrets.kv.v2.create_or_update_secret(
                path=full_path.replace(mount_path, ''),
                secret=data,
                mount_point=self.mount_point
            )
            print(f"✅ Secret '{path}' créé/mis à jour avec succès")
            return True

        except Exception as e:
            print(f"❌ Erreur lors de la création/mise à jour du secret '{path}': {e}")
            return False

    def list_secrets(self, path: str = "") -> List[str]:
        """
        Liste les secrets dans un chemin donné.
        
        Args:
            path: Chemin à lister (par défaut: racine ou composant)
            
        Returns:
            Liste des secrets/sous-chemins
        """
        # Si aucun chemin n'est spécifié et qu'un composant est défini, utiliser le composant
        if not path and self.component_name:
            path = self.component_name
        
        try:
            # Préfixer avec le point de montage et metadata/ si nécessaire
            metadata_path = f"{self.mount_point}/metadata/"
            if not path:
                full_path = f"{self.mount_point}/metadata"
            elif not path.startswith(metadata_path):
                full_path = f"{metadata_path}{path}"
            else:
                full_path = path

            response = self.client.secrets.kv.v2.list_secrets(
                path=full_path.replace(metadata_path, ''),
                mount_point=self.mount_point
            )

            if not response or 'data' not in response or 'keys' not in response['data']:
                print(f"❌ Aucun secret trouvé dans {path}")
                return []

            return response['data']['keys']

        except InvalidPath:
            print(f"❌ Chemin '{path}' non trouvé dans Vault")
            return []
        except Exception as e:
            print(f"❌ Erreur lors de la liste des secrets '{path}': {e}")
            return []

    def delete_secret(self, path: str) -> bool:
        """
        Supprime un secret de Vault.
        
        Args:
            path: Chemin du secret à supprimer
            
        Returns:
            True si succès, False sinon
        """
        # Appliquer le préfixe de composant si nécessaire
        path = self._get_component_path(path)
        
        try:
            # Préfixer avec le point de montage si nécessaire
            mount_path = f"{self.mount_point}/"
            if not path.startswith(mount_path):
                full_path = f"{mount_path}{path}"
            else:
                full_path = path

            self.client.secrets.kv.v2.delete_metadata_and_all_versions(
                path=full_path.replace(mount_path, ''),
                mount_point=self.mount_point
            )
            print(f"✅ Secret '{path}' supprimé avec succès")
            return True

        except InvalidPath:
            print(f"❌ Chemin '{path}' non trouvé dans Vault")
            return False
        except Exception as e:
            print(f"❌ Erreur lors de la suppression du secret '{path}': {e}")
            return False


# Fonction utilitaire pour obtenir un client Vault automatisé
def get_vault_client(component: str = None, verify: str = None) -> VaultClient:
    """
    Obtient un client Vault automatisé pour un composant spécifique.
    
    Args:
        component: Nom du composant (ex: 'redis', 'auth-api')
        verify: Chemin vers le certificat CA pour vérifier le serveur Vault (par défaut: VAULT_CACERT)
               Si None, la vérification TLS est activée avec les certificats système
               Si False, la vérification TLS est désactivée (non recommandé en production)
        
    Returns:
        Un client Vault configuré automatiquement
    """
    return VaultClient(component_name=component, verify=verify)


def main():
    """Fonction principale pour l'exécution en ligne de commande."""
    parser = argparse.ArgumentParser(description='Client Vault pour AuthService')
    parser.add_argument('--url', help='URL de l\'API Vault')
    parser.add_argument('--token', help='Token d\'authentification Vault')
    parser.add_argument('--mount-point', help='Point de montage du moteur de secrets KV', default='secret')
    parser.add_argument('--verify', help='Chemin vers le certificat CA pour vérifier le serveur Vault (par défaut: VAULT_CACERT)')

    subparsers = parser.add_subparsers(dest='command', help='Commande à exécuter')

    # Commande get
    get_parser = subparsers.add_parser('get', help='Récupérer un secret')
    get_parser.add_argument('path', help='Chemin du secret (ex: redis/auth)')
    get_parser.add_argument('--key', help='Clé spécifique à récupérer')

    # Commande put
    put_parser = subparsers.add_parser('put', help='Stocker un secret')
    put_parser.add_argument('path', help='Chemin du secret (ex: redis/auth)')
    put_parser.add_argument('--json', help='Données JSON à stocker')
    put_parser.add_argument('--key', help='Clé à stocker')
    put_parser.add_argument('--value', help='Valeur à stocker pour la clé')

    # Commande list
    list_parser = subparsers.add_parser('list', help='Lister les secrets')
    list_parser.add_argument('path', nargs='?', default='', help='Chemin à lister (par défaut: racine)')

    # Commande delete
    delete_parser = subparsers.add_parser('delete', help='Supprimer un secret')
    delete_parser.add_argument('path', help='Chemin du secret à supprimer')

    # Commande init
    init_parser = subparsers.add_parser('init', help='Initialiser Vault (uniquement si non initialisé)')
    init_parser.add_argument('--shares', type=int, default=3, help='Nombre de clés de déchiffrement')
    init_parser.add_argument('--threshold', type=int, default=2, help='Nombre de clés nécessaires pour déverrouiller')
    init_parser.add_argument('--no-store', action='store_true', help='Ne pas stocker les clés localement')

    # Commande unseal
    unseal_parser = subparsers.add_parser('unseal', help='Déverrouiller Vault')
    unseal_parser.add_argument('keys', nargs='+', help='Clés de déverrouillage')

    args = parser.parse_args()

    # Créer le client Vault
    if args.command != 'init':
        client = VaultClient(url=args.url, token=args.token, mount_point=args.mount_point, verify=args.verify)

    # Exécuter la commande
    if args.command == 'get':
        result = client.get_secret(args.path, args.key)
        if result:
            print(json.dumps(result, indent=2))

    elif args.command == 'put':
        data = {}
        if args.json:
            try:
                data = json.loads(args.json)
            except json.JSONDecodeError:
                print("❌ Format JSON invalide")
                sys.exit(1)
        elif args.key and args.value:
            data = {args.key: args.value}
        else:
            print("❌ Vous devez fournir --json ou --key et --value")
            sys.exit(1)

        client.put_secret(args.path, data)

    elif args.command == 'list':
        secrets = client.list_secrets(args.path)
        for secret in secrets:
            print(secret)

    elif args.command == 'delete':
        client.delete_secret(args.path)

    elif args.command == 'init':
        # Initialisation de Vault (sans client authentifié)
        temp_client = hvac.Client(url=args.url or os.environ.get('VAULT_ADDR', 'http://127.0.0.1:8200'))

        # Vérifier si Vault est déjà initialisé
        if temp_client.sys.is_initialized():
            print("⚠️ Vault est déjà initialisé")
            sys.exit(0)

        # Initialiser Vault
        result = temp_client.sys.initialize(
            secret_shares=args.shares,
            secret_threshold=args.threshold
        )

        print("✅ Vault initialisé avec succès")
        print(f"⚠️ IMPORTANT: Conservez ces informations dans un endroit sûr!")
        print("\nClés de déverrouillage:")
        for i, key in enumerate(result['keys']):
            print(f"  {i + 1}: {key}")

        print("\nToken Root:")
        print(f"  {result['root_token']}")

        # Stocker les clés localement si demandé
        if not args.no_store:
            os.makedirs(os.path.expanduser('~/.vault-keys'), exist_ok=True)
            with open(os.path.expanduser('~/.vault-keys/vault-keys.json'), 'w') as f:
                json.dump({
                    'root_token': result['root_token'],
                    'unseal_keys': result['keys']
                }, f, indent=2)

            os.chmod(os.path.expanduser('~/.vault-keys/vault-keys.json'), 0o600)
            print("\n⚠️ Les clés ont été sauvegardées dans ~/.vault-keys/vault-keys.json")
            print("⚠️ SUPPRIMEZ CE FICHIER EN PRODUCTION!")

    elif args.command == 'unseal':
        # Déverrouiller Vault
        temp_client = hvac.Client(url=args.url or os.environ.get('VAULT_ADDR', 'http://127.0.0.1:8200'))

        # Vérifier si Vault est déjà déverrouillé
        seal_status = temp_client.sys.read_seal_status()
        if not seal_status['sealed']:
            print("✅ Vault est déjà déverrouillé")
            sys.exit(0)

        # Déverrouiller Vault avec les clés fournies
        for key in args.keys:
            result = temp_client.sys.submit_unseal_key(key)
            if not result['sealed']:
                print("✅ Vault déverrouillé avec succès")
                break

        if result['sealed']:
            print(f"⚠️ Vault est toujours verrouillé. {result['progress']}/{result['t']} clés fournies.")

    else:
        parser.print_help()


if __name__ == '__main__':
    main()
