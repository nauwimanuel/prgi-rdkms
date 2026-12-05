"""Pemetaan galat aturan bisnis ke respons REST API."""
from rest_framework import status
from rest_framework.response import Response

from .errors import BusinessRuleError, PermissionDenied


def error_response(exc: BusinessRuleError):
    code = status.HTTP_403_FORBIDDEN if isinstance(exc, PermissionDenied) else status.HTTP_400_BAD_REQUEST
    return Response({"aturan": exc.code, "pesan": exc.message, "kolom": exc.field}, status=code)
