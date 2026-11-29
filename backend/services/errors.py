"""Erros de domínio levantados pelos services.

Os services não conhecem HTTP; o handler em main.py converte estes erros em
respostas JSON com o mesmo formato do FastAPI ({"detail": ...}).
"""


class ServiceError(Exception):
    status_code = 400

    def __init__(self, detail: str, status_code: int | None = None):
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code


class NotFoundError(ServiceError):
    status_code = 404
