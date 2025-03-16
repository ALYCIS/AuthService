from auth.database.database import Database
from auth.database.services.invitation_code_service import InvitationCodeService
from auth.database.services.revoked_token_service import RevokedTokenService
from auth.database.services.user_service import UserService


class AuthenticationDb(Database):

    def __init__(self):
        super().__init__()

    @property
    def user(self):
        return UserService(session=self.session)

    @property
    def invitation_code(self):
        return InvitationCodeService(self.session)

    @property
    def revoked_token(self):
        return RevokedTokenService(self.session)
