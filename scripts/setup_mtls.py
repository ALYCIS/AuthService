#!/usr/bin/env python3
"""
Script pour configurer mTLS entre les services de l'AuthService
Utilise la fonction generate_certificate existante
"""

import os
import sys
import logging
from typing import List
import argparse

# Ajout du répertoire parent au path pour importer les modules du projet
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from scripts.generate_certificates import generate_certificate

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("setup_mtls")

# Répertoire pour les certificats
CERT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "traefik", "certs")
CA_DIR = os.path.join(CERT_DIR, "ca")
SERVICES_DIR = os.path.join(CERT_DIR, "services")

# Liste des services qui nécessitent des certificats
DEFAULT_SERVICES = ["traefik", "vault", "redis", "auth-service"]

def setup_mtls(services: List[str] = None, force: bool = False):
    """
    Configure mTLS pour les services spécifiés
    
    Args:
        services: Liste des services pour lesquels générer des certificats
        force: Si True, régénère les certificats même s'ils existent déjà
    """
    if services is None:
        services = DEFAULT_SERVICES
    
    # Création des répertoires
    os.makedirs(CA_DIR, exist_ok=True)
    os.makedirs(SERVICES_DIR, exist_ok=True)
    
    # Génération du certificat CA s'il n'existe pas ou si force=True
    ca_key = os.path.join(CA_DIR, "ca.key")
    ca_crt = os.path.join(CA_DIR, "ca.crt")
    
    if force or not os.path.exists(ca_crt) or not os.path.exists(ca_key):
        logger.info("Génération du certificat CA")
        ca_result = generate_certificate(
            name="ca",
            destination=CA_DIR,
            cert_type="ca",
            service_name="AuthService Root CA",
            domains=["authservice.internal", "auth.internal"],
            days=3650  # 10 ans
        )
        ca_key = ca_result["key"]
        ca_crt = ca_result["crt"]
    else:
        logger.info("Utilisation du certificat CA existant")
    
    # Génération des certificats pour chaque service
    for service in services:
        service_dir = os.path.join(SERVICES_DIR, service)
        os.makedirs(service_dir, exist_ok=True)
        
        service_key = os.path.join(service_dir, f"{service}.key")
        service_crt = os.path.join(service_dir, f"{service}.crt")
        
        if force or not os.path.exists(service_crt) or not os.path.exists(service_key):
            logger.info(f"Génération du certificat pour le service: {service}")
            
            # Domaines pour le certificat
            domains = [
                service,
                f"{service}.internal",
                f"{service}.authservice.internal"
            ]
            
            # Génération du certificat serveur
            service_result = generate_certificate(
                name=service,
                destination=service_dir,
                cert_type="server",
                service_name=f"AuthService {service.capitalize()}",
                domains=domains,
                ca_key=ca_key,
                ca_crt=ca_crt,
                days=365  # 1 an
            )
            
            # Création du fichier PEM combiné (certificat + clé)
            with open(os.path.join(service_dir, f"{service}.pem"), "w") as pem_file:
                with open(service_result["crt"], "r") as crt_file:
                    pem_file.write(crt_file.read())
                with open(service_result["key"], "r") as key_file:
                    pem_file.write(key_file.read())
            
            # Création du bundle CA + certificat pour la validation
            with open(os.path.join(service_dir, f"{service}-chain.pem"), "w") as chain_file:
                with open(service_result["crt"], "r") as crt_file:
                    chain_file.write(crt_file.read())
                with open(ca_crt, "r") as ca_file:
                    chain_file.write(ca_file.read())
            
            logger.info(f"Certificat pour {service} généré avec succès")
        else:
            logger.info(f"Le certificat pour {service} existe déjà")
    
    # Création d'un fichier README avec des instructions
    readme_path = os.path.join(CERT_DIR, "README.md")
    with open(readme_path, "w") as readme_file:
        readme_file.write("""# Certificats mTLS pour AuthService

Ce répertoire contient les certificats utilisés pour sécuriser les communications internes entre les services via mTLS (mutual TLS).

## Structure

- `ca/` - Autorité de certification (CA) utilisée pour signer tous les certificats
- `services/` - Certificats pour chaque service

## Utilisation

Pour chaque service, les fichiers suivants sont disponibles:

- `{service}.key` - Clé privée
- `{service}.crt` - Certificat public
- `{service}.pem` - Combinaison du certificat et de la clé (format PEM)
- `{service}-chain.pem` - Chaîne de certificats incluant le certificat du service et celui de la CA

## Renouvellement

Les certificats de service sont valides pour 1 an. La CA est valide pour 10 ans.
Utilisez le script `setup_mtls.py` pour régénérer les certificats.

## Sécurité

- Gardez les clés privées (`.key`) et la CA sécurisées
- En production, utilisez un système de gestion de secrets comme Vault pour stocker ces informations
- Mettez en place un système de rotation automatique des certificats
""")
    
    logger.info(f"Documentation générée: {readme_path}")
    logger.info("Configuration mTLS terminée avec succès")

def main():
    parser = argparse.ArgumentParser(description="Configuration mTLS pour AuthService")
    parser.add_argument(
        "--services", 
        nargs="+", 
        help="Liste des services pour lesquels générer des certificats"
    )
    parser.add_argument(
        "--force", 
        action="store_true", 
        help="Régénérer les certificats même s'ils existent déjà"
    )
    
    args = parser.parse_args()
    setup_mtls(services=args.services, force=args.force)

if __name__ == "__main__":
    main()
