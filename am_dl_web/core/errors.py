class ServiceError(Exception):
    pass


class BadRequest(ServiceError):
    pass


class FormatUnavailable(ServiceError):
    def __init__(self, codec):
        super().__init__(f'no {codec} stream in master playlist')
        self.codec = codec


class RateLimited(ServiceError):
    def __init__(self):
        super().__init__('bad status: 429')
