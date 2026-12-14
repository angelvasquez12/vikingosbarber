import uuid

import requests
from django.conf import settings

TIEMPO_ESPERA = 5  # segundos máximos esperando al otro sistema

# Guardamos el token en memoria para no iniciar sesión en cada llamada
_token_guardado = None


class ErrorIntegracion(Exception):
    """Error al comunicarse con el otro sistema."""

    def __init__(self, mensaje, status=503, datos=None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.status = status
        self.datos = datos



def obtener_token(renovar=False):
    global _token_guardado


    if settings.INTEGRACION_TOKEN:
        return settings.INTEGRACION_TOKEN


    if not settings.INTEGRACION_LOGIN_URL:
        return None


    if _token_guardado and not renovar:
        return _token_guardado

    try:
        respuesta = requests.post(
            settings.INTEGRACION_LOGIN_URL,
            json={"username": settings.INTEGRACION_USUARIO, "password": settings.INTEGRACION_CLAVE},
            timeout=TIEMPO_ESPERA,
        )
    except requests.RequestException:
        raise ErrorIntegracion("No se pudo conectar con MICRO-STORE.", status=503)

    if respuesta.status_code != 200:
        raise ErrorIntegracion("MICRO-STORE rechazó nuestras credenciales.", status=502)

    datos = respuesta.json()

    _token_guardado = datos.get("access") or datos.get("token")
    return _token_guardado



def llamar(metodo, ruta, encabezados_extra=None, **opciones):
    if not settings.INTEGRACION_API_URL:
        raise ErrorIntegracion("Falta configurar INTEGRACION_API_URL en el archivo .env.", status=503)

    url = settings.INTEGRACION_API_URL.rstrip("/") + ruta

    for intento in (1, 2):

        encabezados = dict(encabezados_extra or {})
        token = obtener_token(renovar=(intento == 2))
        if token:
            encabezados["Authorization"] = f"Bearer {token}"

        try:
            respuesta = requests.request(metodo, url, headers=encabezados, timeout=TIEMPO_ESPERA, **opciones)
        except requests.Timeout:
            raise ErrorIntegracion("MICRO-STORE tardó demasiado en responder.", status=504)
        except requests.RequestException:
            raise ErrorIntegracion("No se pudo conectar con MICRO-STORE.", status=503)

        if respuesta.status_code == 401 and intento == 1 and settings.INTEGRACION_LOGIN_URL:
            continue
        break

    try:
        datos = respuesta.json()
    except ValueError:
        raise ErrorIntegracion("MICRO-STORE no respondió un JSON válido.", status=502)

    return respuesta.status_code, datos


def listar_productos():
    status, datos = llamar("GET", "/products/")
    if status != 200:
        raise ErrorIntegracion("No se pudo obtener el catálogo de MICRO-STORE.", status=502, datos=datos)
    return datos  # [{"id": 1, "sku": "...", "name": "...", "price": "40000", "stock": 71, ...}]


def crear_pedido(items):
    cuerpo = {"items": items}

    encabezados = {"Idempotency-Key": str(uuid.uuid4())}
    return llamar("POST", "/orders/", encabezados_extra=encabezados, json=cuerpo)  


def consultar_pedido(codigo):
    status, datos = llamar("GET", f"/orders/{codigo}/")
    if status == 404:
        raise ErrorIntegracion("MICRO-STORE no encontró el pedido.", status=404, datos=datos)
    if status != 200:
        raise ErrorIntegracion("No se pudo consultar el pedido en MICRO-STORE.", status=502, datos=datos)
    return datos  # {"tracking_code": "...", "status": "preparing", "status_label": "...", "total": "...", ...}
