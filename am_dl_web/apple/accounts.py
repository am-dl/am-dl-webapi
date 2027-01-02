from am_dl_web.core.errors import ServiceError


class UserToken:
    def __init__(self, token):
        self.token = token

    def get(self):
        if not self.token:
            raise ServiceError('MEDIA_USER_TOKEN is not set')
        return self.token
