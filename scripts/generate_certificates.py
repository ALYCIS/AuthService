#!/usr/bin/env python3
"""
Générateur de certificats flexible et générique
"""

import argparse
import os
import subprocess
import sys
import tempfile
import logging
from typing import List, Dict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('cert-generator')

DEFAULT_KEY_SIZE = 4096
DEFAULT_DAYS = 3650
DEFAULT_DESTINATION = "./certs"

OPENSSL_CNF_TEMPLATE = """
[ req ]
default_bits = {key_size}
prompt = no
default_md = sha256
req_extensions = req_ext
distinguished_name = dn
{x509_ext}

[ dn ]
C = FR
ST = Paris
L = Paris
O = AuthService
OU = {service_name}
CN = {common_name}

[ v3_ca ]
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer
basicConstraints = critical, CA:true
keyUsage = critical, digitalSignature, cRLSign, keyCertSign

[ v3_server ]
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer:always
basicConstraints = critical, CA:false
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[ v3_client ]
basicConstraints = CA:FALSE
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth
nsCertType = client
subjectAltName = @alt_names

[ req_ext ]
subjectAltName = @alt_names

[ alt_names ]
{alt_names}
"""

def run_command(command: str, shell: bool = True) -> str:
    logger.debug(f"Exécution: {command}")
    result = subprocess.run(command, shell=shell, text=True, capture_output=True)
    
    if result.returncode != 0:
        logger.error(f"Erreur lors de l'exécution de la commande: {command}")
        logger.error(result.stderr)
        sys.exit(result.returncode)
    return result.stdout.strip()

def generate_key_command(key_path: str, key_size: int = DEFAULT_KEY_SIZE) -> str:
    return f"openssl genrsa -out {key_path} {key_size}"

def generate_alt_names(domains: List[str], ips: List[str]) -> str:
    alt_names = []
    
    for i, domain in enumerate(domains, 1):
        alt_names.append(f"DNS.{i} = {domain}")
    
    for i, ip in enumerate(ips, 1):
        alt_names.append(f"IP.{i} = {ip}")
    
    return "\n".join(alt_names)

def generate_openssl_config(
    common_name: str,
    service_name: str,
    domains: List[str],
    ips: List[str],
    key_size: int = DEFAULT_KEY_SIZE,
    cert_type: str = "server"
) -> str:
    alt_names = generate_alt_names(domains, ips)
    x509_ext = ""
    
    if cert_type == "ca":
        x509_ext = "x509_extensions = v3_ca"
    elif cert_type == "server":
        x509_ext = "x509_extensions = v3_server"
    elif cert_type == "client":
        x509_ext = "x509_extensions = v3_client"
    
    return OPENSSL_CNF_TEMPLATE.format(
        key_size=key_size,
        service_name=service_name,
        common_name=common_name,
        alt_names=alt_names,
        x509_ext=x509_ext
    )

def generate_certificate(
    name: str,
    destination: str = DEFAULT_DESTINATION,
    cert_type: str = "server",
    service_name: str = None,
    domains: List[str] = None,
    ips: List[str] = None,
    key_size: int = DEFAULT_KEY_SIZE,
    days: int = None,
    ca_key: str = None,
    ca_crt: str = None
) -> Dict[str, str]:
    if service_name is None:
        service_name = cert_type.capitalize()
    
    if domains is None:
        domains = [name]
    
    if ips is None:
        ips = ["127.0.0.1"]
    
    if days is None:
        if cert_type == "ca":
            days = DEFAULT_DAYS
        elif cert_type == "server":
            days = 730  # 2 ans
        else:  # client
            days = 365  # 1 an
    
    logger.info(f"Génération du certificat {cert_type} pour: {name}")
    
    os.makedirs(destination, exist_ok=True)
    
    key_path = os.path.join(destination, f"{name}.key")
    crt_path = os.path.join(destination, f"{name}.crt")
    
    # Générer la clé privée
    if not os.path.exists(key_path):
        logger.info(f"Génération de la clé privée: {key_path}")
        run_command(generate_key_command(key_path, key_size))
    else:
        logger.info(f"La clé privée existe déjà: {key_path}")
    
    # Générer le certificat selon le type
    if cert_type == "ca":
        # Générer un certificat auto-signé pour la CA
        config = generate_openssl_config(
            common_name=name,
            service_name=service_name,
            domains=domains,
            ips=ips,
            key_size=key_size,
            cert_type="ca"
        )
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as temp_file:
            temp_file.write(config)
            config_path = temp_file.name
        
        logger.info(f"Génération du certificat CA: {crt_path}")
        run_command(
            f"openssl req -x509 -new -nodes -key {key_path} -sha256 -days {days} "
            f"-out {crt_path} -config {config_path}"
        )
        
        os.unlink(config_path)
        
        logger.info(f"Autorité de certification générée: {crt_path}")
    else:
        # Vérifier que les certificats CA sont fournis
        if ca_key is None or ca_crt is None:
            logger.error(f"Les certificats CA sont requis pour générer un certificat {cert_type}")
            sys.exit(1)
        
        # Vérifier que les certificats CA existent
        if not os.path.exists(ca_key) or not os.path.exists(ca_crt):
            logger.error(f"Les certificats CA n'existent pas: {ca_key}, {ca_crt}")
            sys.exit(1)
        
        # Générer un certificat signé par la CA
        csr_path = os.path.join(destination, f"{name}.csr")
        
        config = generate_openssl_config(
            common_name=name,
            service_name=service_name,
            domains=domains,
            ips=ips,
            key_size=key_size,
            cert_type=cert_type
        )
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as temp_file:
            temp_file.write(config)
            config_path = temp_file.name
        
        logger.info(f"Génération de la demande de signature: {csr_path}")
        run_command(
            f"openssl req -new -key {key_path} -out {csr_path} -config {config_path}"
        )
        
        extension = f"v3_{cert_type}"
        
        logger.info(f"Signature du certificat avec la CA: {crt_path}")
        run_command(
            f"openssl x509 -req -in {csr_path} -CA {ca_crt} -CAkey {ca_key} "
            f"-CAcreateserial -out {crt_path} -days {days} "
            f"-extensions {extension} -extfile {config_path}"
        )
        
        os.unlink(config_path)
        os.unlink(csr_path)
        
        logger.info(f"Certificat {cert_type} généré: {crt_path}")
    
    return {
        "key": key_path,
        "crt": crt_path
    }

def main():
    parser = argparse.ArgumentParser(
        description="Générateur de certificats flexible et générique",
        epilog="Exemple: ./generate_certificates.py --type ca --name my-ca --destination ./certs"
    )
    
    parser.add_argument("--type", "-t", choices=["ca", "server", "client"], required=True,
                      help="Type de certificat à générer (ca, server, client)")
    parser.add_argument("--name", "-n", required=True,
                      help="Nom du certificat (utilisé pour le nom de fichier et le CN par défaut)")
    parser.add_argument("--service-name", "-sn", 
                      help="Nom du service (OU)")
    parser.add_argument("--destination", "-d", default=DEFAULT_DESTINATION,
                      help=f"Répertoire de destination (défaut: {DEFAULT_DESTINATION})")
    parser.add_argument("--domains", "-dns", nargs="+",
                      help="Noms de domaine alternatifs")
    parser.add_argument("--ips", "-ip", nargs="+",
                      help="Adresses IP alternatives")
    parser.add_argument("--key-size", "-k", type=int, default=DEFAULT_KEY_SIZE,
                      help=f"Taille de la clé en bits (défaut: {DEFAULT_KEY_SIZE})")
    parser.add_argument("--days", type=int,
                      help="Durée de validité en jours")
    parser.add_argument("--ca-key",
                      help="Chemin vers la clé privée de la CA (requis pour server et client)")
    parser.add_argument("--ca-crt",
                      help="Chemin vers le certificat de la CA (requis pour server et client)")
    parser.add_argument("--verbose", "-v", action="store_true",
                      help="Afficher les messages de débogage")
    
    args = parser.parse_args()
    
    if args.verbose:
        logger.setLevel(logging.DEBUG)
    
    # Vérifier les arguments requis selon le type de certificat
    if args.type in ["server", "client"] and (args.ca_key is None or args.ca_crt is None):
        parser.error(f"Les arguments --ca-key et --ca-crt sont requis pour le type {args.type}")
    
    destination = os.path.abspath(args.destination)
    logger.info(f"Répertoire de destination: {destination}")
    
    os.makedirs(destination, exist_ok=True)
    
    # Générer le certificat
    generate_certificate(
        name=args.name,
        destination=destination,
        cert_type=args.type,
        service_name=args.service_name,
        domains=args.domains,
        ips=args.ips,
        key_size=args.key_size,
        days=args.days,
        ca_key=args.ca_key,
        ca_crt=args.ca_crt
    )
    
    logger.info("Génération des certificats terminée avec succès!")
    return 0

if __name__ == "__main__":
    sys.exit(main())
