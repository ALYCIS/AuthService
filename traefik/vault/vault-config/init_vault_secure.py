#!/usr/bin/env python3
"""
Script d'initialisation simplifié pour HashiCorp Vault
Ce script initialise Vault et sauvegarde les clés d'unsealing et le token root.
"""

import os
import json
import time
import logging
import requests

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('vault-init')

# Configuration
VAULT_ADDR = os.environ.get('VAULT_ADDR', 'http://localhost:8700')
# Stockage des clés dans le projet plutôt que dans le répertoire personnel
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..'))
VAULT_KEYS_DIR = os.path.join(PROJECT_ROOT, 'vault-keys')
VAULT_KEYS_FILE = os.path.join(VAULT_KEYS_DIR, 'vault-secure-keys.json')


def wait_for_vault():
    """Attend que Vault soit prêt."""
    logger.info("Attente du démarrage de Vault...")
    while True:
        try:
            response = requests.get(f"{VAULT_ADDR}/v1/sys/health", timeout=5)
            if response.status_code in (200, 429, 472, 473, 501, 503):
                logger.info("Vault est démarré!")
                return
        except requests.exceptions.RequestException:
            logger.info("En attente de Vault...")
            time.sleep(1)


def is_vault_initialized():
    """Vérifie si Vault est déjà initialisé."""
    try:
        response = requests.get(f"{VAULT_ADDR}/v1/sys/init")
        return response.json().get('initialized', False)
    except requests.exceptions.RequestException as e:
        logger.error(f"Erreur lors de la vérification de l'initialisation de Vault: {e}")
        return False


def initialize_vault(shares=3, threshold=2):
    """Initialise Vault avec le nombre spécifié de clés et le seuil."""
    try:
        payload = {
            "secret_shares": shares,
            "secret_threshold": threshold
        }
        response = requests.put(f"{VAULT_ADDR}/v1/sys/init", json=payload)
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Erreur lors de l'initialisation de Vault: {e}")
        return None


def unseal_vault(keys, threshold):
    """Déverrouille Vault avec les clés fournies."""
    logger.info("Déverrouillage de Vault...")
    for i, key in enumerate(keys[:threshold]):
        try:
            payload = {"key": key}
            response = requests.put(f"{VAULT_ADDR}/v1/sys/unseal", json=payload)
            result = response.json()
            if not result.get('sealed'):
                logger.info("Vault est déverrouillé!")
                return True
            logger.info(f"Clé {i+1}/{threshold} appliquée. Progression: {result.get('progress')}/{result.get('t')}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur lors du déverrouillage de Vault: {e}")
    return False


def save_vault_keys(init_response):
    """Sauvegarde les clés et le token root de Vault dans un fichier sécurisé."""
    os.makedirs(VAULT_KEYS_DIR, exist_ok=True)
    with open(VAULT_KEYS_FILE, 'w') as f:
        json.dump(init_response, f, indent=2)
    os.chmod(VAULT_KEYS_FILE, 0o600)
    logger.info(f"Clés Vault sauvegardées dans {VAULT_KEYS_FILE}")
    logger.warning("⚠️ IMPORTANT: Conservez ces informations dans un endroit sûr et supprimez ce fichier en production!")
    
    # Afficher également les clés dans la console pour faciliter la copie
    logger.info("Token Root: " + init_response.get('root_token', ''))
    logger.info("Clés de déverrouillage:")
    for i, key in enumerate(init_response.get('keys', [])):
        logger.info(f"  Clé {i+1}: {key}")


def enable_kv_secrets_engine(root_token):
    """Active le moteur de secrets KV version 2."""
    headers = {"X-Vault-Token": root_token}
    
    # Activer le moteur de secrets KV version 2
    logger.info("Activation du moteur de secrets KV version 2...")
    try:
        response = requests.post(
            f"{VAULT_ADDR}/v1/sys/mounts/secret",
            headers=headers,
            json={"type": "kv", "options": {"version": "2"}}
        )
        if response.status_code == 204:
            logger.info("Moteur de secrets KV version 2 activé avec succès.")
            return True
        else:
            logger.error(f"Erreur lors de l'activation du moteur de secrets KV: {response.text}")
            return False
    except requests.exceptions.RequestException as e:
        logger.error(f"Erreur lors de l'activation du moteur de secrets KV: {e}")
        return False


def main():
    """Fonction principale."""
    # Nombre de clés d'unsealing et seuil requis
    shares = 3  # Nombre total de clés
    threshold = 2  # Nombre de clés requises pour déverrouiller
    
    wait_for_vault()
    
    if is_vault_initialized():
        logger.info("Vault est déjà initialisé.")
        
        # Vérifier si nous avons les clés sauvegardées
        if os.path.exists(VAULT_KEYS_FILE):
            with open(VAULT_KEYS_FILE, 'r') as f:
                keys_data = json.load(f)
                
            # Vérifier si Vault est scellé
            response = requests.get(f"{VAULT_ADDR}/v1/sys/seal-status")
            if response.json().get('sealed', True):
                logger.info("Vault est scellé. Déverrouillage en cours...")
                unseal_keys = keys_data.get('keys', [])
                unseal_vault(unseal_keys, threshold)
            
            logger.info("Vault est prêt à être utilisé.")
            logger.info(f"Token Root: {keys_data.get('root_token')}")
            return
        else:
            logger.warning("Vault est initialisé mais nous n'avons pas les clés sauvegardées.")
            logger.warning("Vous devrez utiliser les clés existantes pour déverrouiller Vault.")
            return
    
    logger.info(f"Initialisation de Vault avec {shares} clés et un seuil de {threshold}...")
    init_response = initialize_vault(shares=shares, threshold=threshold)
    
    if not init_response:
        logger.error("Échec de l'initialisation de Vault.")
        return
    
    save_vault_keys(init_response)
    
    unseal_keys = init_response.get('keys', [])
    root_token = init_response.get('root_token')
    
    if unseal_vault(unseal_keys, threshold):
        logger.info("Activation du moteur de secrets KV...")
        if enable_kv_secrets_engine(root_token):
            logger.info("✅ Initialisation de Vault terminée avec succès!")
            logger.info(f"Token Root: {root_token}")
            logger.info(f"Clés d'unsealing: Sauvegardées dans {VAULT_KEYS_FILE}")
            logger.info("Vous pouvez maintenant configurer manuellement vos secrets.")
        else:
            logger.error("Échec de l'activation du moteur de secrets KV.")
    else:
        logger.error("Échec du déverrouillage de Vault.")


if __name__ == "__main__":
    main()
