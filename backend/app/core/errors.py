class AppError(Exception):
    """Erro esperado, com mensagem que pode ser mostrada ao usuário."""

    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class InvalidDataError(AppError):
    status_code = 422
