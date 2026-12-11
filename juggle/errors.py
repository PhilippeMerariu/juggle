"""Domain errors raised by services and translated to HTTP responses by the server."""


class AppError(Exception):
    status = 500
    code = "internal_error"

    def __init__(self, message, fields=None):
        super().__init__(message)
        self.message = message
        self.fields = fields or {}

    def to_dict(self):
        error = {"code": self.code, "message": self.message}
        if self.fields:
            error["fields"] = self.fields
        return {"error": error}


class ValidationError(AppError):
    status = 400
    code = "validation_error"


class NotFound(AppError):
    status = 404
    code = "not_found"


class Conflict(AppError):
    status = 409
    code = "conflict"


class UnsupportedMediaType(AppError):
    status = 415
    code = "unsupported_media_type"


class MethodNotAllowed(AppError):
    status = 405
    code = "method_not_allowed"
