import logging

from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def manejar_errores(exc, context):

    respuesta = exception_handler(exc, context)
    if respuesta is not None:
        return respuesta

    logger.exception("Error interno en la API", exc_info=exc)
    return Response(
        {"detail": "Error interno del servidor. Intenta nuevamente más tarde."},
        status=500,
    )
