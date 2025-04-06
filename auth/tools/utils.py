"""
Utilitaires généraux pour l'application
"""
import logging
import re
from urllib.parse import urlencode
from typing import Dict, Optional, Any, Tuple, Union

from url_normalize import url_normalize
from auth.core.exceptions import BadRequestError

logger = logging.getLogger(__name__)


def normalize_url(base_url: str, query_params: Optional[Dict[str, Any]] = None) -> str:
    """
    Normalise une URL en utilisant la librairie url_normalize
    """
    return url_normalize(f"{base_url}?{urlencode(query_params or {})}")


def format_phone_number_for_whatsapp(phone_number: str, validate: bool = True) -> str:
    """
    Formate un numéro de téléphone pour l'API WhatsApp.
    Accepte différents formats d'entrée et les convertit au format international sans '+'
    
    Args:
        phone_number: Numéro de téléphone dans n'importe quel format
        validate: Si True, vérifie que le numéro est valide avant de le formater
        
    Returns:
        Numéro de téléphone formaté pour WhatsApp (ex: 33612345678)
        
    Raises:
        BadRequestError: Si le numéro n'est pas valide et validate=True
    """
    # Supprimer les espaces, tirets et autres caractères non numériques sauf le '+'
    cleaned = re.sub(r'[^0-9+]', '', phone_number)
    
    # Format français standard: 0XXXXXXXXX (tous les numéros français)
    if re.match(r'^0\d{9}$', cleaned):
        # Convertir 0XXXXXXXXX en 33XXXXXXXXX
        formatted = '33' + cleaned[1:]
    
    # Format international avec +33: +33XXXXXXXXX
    elif re.match(r'^\+33\d{9}$', cleaned):
        # Convertir +33XXXXXXXXX en 33XXXXXXXXX
        formatted = cleaned[1:]
    
    # Format avec 033 au début: 033XXXXXXXXX
    elif re.match(r'^033\d{9}$', cleaned):
        # Convertir 033XXXXXXXXX en 33XXXXXXXXX
        formatted = cleaned[1:]
    
    # Format déjà correct: 33XXXXXXXXX
    elif re.match(r'^33\d{9}$', cleaned):
        formatted = cleaned
        
    # Format pour comptes professionnels WhatsApp (numéros internationaux)
    elif re.match(r'^\+?\d{10,15}$', cleaned):
        # Si le numéro commence par +, le supprimer
        formatted = cleaned.lstrip('+')
    
    # Format invalide
    else:
        if validate:
            raise BadRequestError(
                "Format de numéro invalide. Formats acceptés: 0XXXXXXXXX, +33XXXXXXXXX, 033XXXXXXXXX, 33XXXXXXXXX "
                "ou numéro international pour comptes professionnels"
            )
        return cleaned
    
    # Vérifier que le numéro formaté est valide (entre 10 et 15 chiffres)
    if validate and (len(formatted) < 10 or len(formatted) > 15):
        raise BadRequestError("Le numéro de téléphone doit contenir entre 10 et 15 chiffres")
    
    return formatted
