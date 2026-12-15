from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

from .errors import ApiError


def api_exception_handler(exc, context):
    """Uniform error envelope: {"error": {"code", "message", "fields"?}}."""
    if isinstance(exc, ApiError):
        return Response({"error": {"code": exc.code, "message": exc.message}}, status=exc.status)
    response = exception_handler(exc, context)
    if response is None:
        return None
    if isinstance(exc, ValidationError):
        fields = response.data if isinstance(response.data, dict) else {"non_field_errors": response.data}
        first = next(iter(fields.values()))
        msg = first[0] if isinstance(first, list) and first else "Invalid input."
        response.data = {"error": {"code": "validation_error", "message": str(msg), "fields": fields}}
    else:
        detail = response.data.get("detail", "Request failed.") if isinstance(response.data, dict) else "Request failed."
        response.data = {"error": {"code": "error", "message": str(detail)}}
    return response
