import logging
import secrets

import httpx
from typing import Dict, Any, Optional


from auth.core.settings.whatsapp import whatsapp_settings
from auth.models.whatsapp_user import WhatsAppUser
from auth.services.oauth_base_service import OAuthBaseService
from auth.core.exceptions import UnauthorizedError
from auth.tools import utils

logger = logging.getLogger(__name__)


class WhatsAppAuthService(OAuthBaseService):
    """
    Service pour gérer l'authentification avec WhatsApp Business API
    """
    def __init__(self):
        super().__init__()

    def get_authorization_url(self, redirect_uri: str, state: Optional[str] = None, scope_type: str = "basic") -> str:
        """
        Génère l'URL d'autorisation WhatsApp/Facebook OAuth
        
        Args:
            redirect_uri: URI de redirection après authentification
            state: État à préserver pendant le flux OAuth
            scope_type: Type de scope demandé ("basic" ou "extended")
            
        Returns:
            URL d'autorisation WhatsApp/Facebook
            
        Raises:
            UnauthorizedError: Si les identifiants WhatsApp ne sont pas configurés
        """
        # Vérifier si les identifiants WhatsApp sont configurés
        print("--------recupération de l'url d'auth pour whatsapp-----------")
        if not whatsapp_settings.whatsapp_app_id:
            raise UnauthorizedError("App ID WhatsApp non configuré. "
                                    "Veuillez définir WHATSAPP_APP_ID dans le fichier .env")
        
        # Déterminer le scope à utiliser en fonction du type demandé
        if scope_type == "extended":
            # Scope étendu avec gestion d'entreprise
            scope = whatsapp_settings.whatsapp_extended_scope
        else:
            # Scope de base pour WhatsApp Business
            scope = whatsapp_settings.whatsapp_basic_scope
        print("--------scope: ", scope)
        params = {
            'client_id': whatsapp_settings.whatsapp_app_id,
            'redirect_uri': redirect_uri,
            'response_type': 'code',
            'scope': scope
        }
        
        if state:
            params['state'] = state
        print("--------params: ", params)
        auth_url = utils.normalize_url(whatsapp_settings.whatsapp_auth_uri, params)
        print("--------auth_url: ", auth_url)
        return auth_url

    async def exchange_code_for_token(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """
        Échange un code d'autorisation contre un token d'accès
        
        Args:
            code: Code d'autorisation
            redirect_uri: URI de redirection utilisée lors de la demande
            
        Returns:
            Réponse du token WhatsApp/Facebook
            
        Raises:
            UnauthorizedError: Si les identifiants WhatsApp ne sont pas configurés
        """
        # Vérifier si les identifiants WhatsApp sont configurés
        if not whatsapp_settings.whatsapp_app_id or not whatsapp_settings.whatsapp_app_secret:
            raise UnauthorizedError("Identifiants WhatsApp non configurés. "
                                    "Veuillez définir WHATSAPP_APP_ID et WHATSAPP_APP_SECRET dans le fichier .env")
            
        token_params = {
            'client_id': whatsapp_settings.whatsapp_app_id,
            'client_secret': whatsapp_settings.whatsapp_app_secret,
            'code': code,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code'
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                whatsapp_settings.whatsapp_token_uri,
                params=token_params
            )
            
            if response.status_code != 200:
                logger.error(f"Erreur lors de l'échange du code WhatsApp: {response.text}")
                raise UnauthorizedError(f"Erreur lors de l'échange du code: {response.text}")
                
            return response.json()

    async def get_user_info(self, access_token: str) -> WhatsAppUser:
        """
        Récupère les informations de l'utilisateur à partir du token d'accès
        
        Args:
            access_token: Token d'accès WhatsApp/Facebook
            
        Returns:
            Informations de l'utilisateur WhatsApp
        """
        # Récupérer les informations de base de l'utilisateur
        fields = "id,name,business_name"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{whatsapp_settings.whatsapp_userinfo_uri}",
                params={
                    'fields': fields,
                    'access_token': access_token
                }
            )
            print("-------------response :", response)
            response.raise_for_status()
            
            if response.status_code != 200:
                logger.error(f"Erreur lors de la récupération des informations utilisateur WhatsApp: {response.text}")
                raise UnauthorizedError(f"Erreur lors de la récupération des informations utilisateur: {response.text}")
                
            user_info = response.json()
            
            # Récupérer le numéro de téléphone si disponible (nécessite des permissions supplémentaires)
            try:
                phone_response = await client.get(
                    f"{whatsapp_settings.whatsapp_api_base_url}/{whatsapp_settings.whatsapp_api_version}/{user_info['id']}/phone_numbers",
                    params={'access_token': access_token}
                )
                
                if phone_response.status_code == 200:
                    phone_data = phone_response.json()
                    if 'data' in phone_data and len(phone_data['data']) > 0:
                        user_info['phone_number'] = phone_data['data'][0].get('display_phone_number')
            except Exception as e:
                logger.warning(f"Impossible de récupérer le numéro de téléphone: {str(e)}")
            
            # Construire l'objet WhatsAppUser
            return WhatsAppUser(
                id=user_info.get('id'),
                name=user_info.get('name'),
                business_name=user_info.get('business_name'),
                phone_number=user_info.get('phone_number')
            )

    async def _get_or_create_user(self, whatsapp_user: WhatsAppUser) -> Any:
        """
        Récupère ou crée un utilisateur à partir des informations WhatsApp
        
        Args:
            whatsapp_user: Informations de l'utilisateur WhatsApp
            
        Returns:
            Utilisateur
        """
        whatsapp_email = f"{whatsapp_user.id}@whatsapp.business"

        # L'utilisateur n'existe pas, le créer
        username = whatsapp_user.name or f"user_{whatsapp_user.id[:8]}"
        username = username.lower().replace(" ", "_")
        handle = f'@{username}'

        password = secrets.token_urlsafe(16)
        hashed_password = self.auth_service.get_password_hash(password)

        # Déterminer le prénom et le nom de famille
        first_name = ""
        last_name = ""
        if whatsapp_user.name:
            name_parts = whatsapp_user.name.split()
            first_name = name_parts[0] if name_parts else ""
            last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""

        # Créer l'utilisateur avec uniquement les informations essentielles
        user = await self.user_service.db_service.create_user(
            username=username,
            first_name=first_name,
            last_name=last_name,
            email=whatsapp_email,
            handle=handle,
            hashed_password=hashed_password,
            phone_number=whatsapp_user.phone_number,
            is_active=True,
            is_superuser=False
        )

        return user
    
    def _prepare_token_data(self, token_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prépare les données du token WhatsApp pour Redis
        
        Args:
            token_response: Réponse du token WhatsApp/Facebook
            
        Returns:
            Données du token formatées
        """
        return {
            "access_token": token_response.get("access_token"),
            "token_type": token_response.get("token_type", "bearer"),
            "expires_in": token_response.get("expires_in"),
            "app_id": whatsapp_settings.whatsapp_app_id,
            "app_secret": whatsapp_settings.whatsapp_app_secret,
            "scopes": token_response.get("scope", "").split(",") if token_response.get("scope") else []
        }
