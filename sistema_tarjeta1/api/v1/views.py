import uuid

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from fidelizacion.models import InstrumentoFinanciero, Movimiento, Tarjeta

from ..permisos import EsSistemaExterno
from .serializers import TransferenciaEntranteSerializer, TransferenciaSerializer

def buscar_cuenta(numero):
    """Busca una cuenta interna por su número (UUID). Devuelve None si no existe."""
    try:
        return InstrumentoFinanciero.objects.select_related("tarjeta__cliente").get(pk=numero, es_interno=True)
    except (InstrumentoFinanciero.DoesNotExist, ValidationError, ValueError):
        return None


def numero_de(instrumento):
    """Número de cuenta que se muestra: el UUID si es interna, el identificador si es externa."""
    return str(instrumento.id) if instrumento.es_interno else instrumento.identificador_externo


def ocultar_nombre(nombre):
    """'Juan Pérez Soto' -> 'Juan P. S.' (no exponemos el nombre completo a otro sistema)."""
    partes = nombre.split()
    if not partes:
        return ""
    return " ".join([partes[0]] + [p[0] + "." for p in partes[1:]])


def datos_movimiento(movimiento, cuenta_propia):
    """Convierte un movimiento en diccionario, visto desde la cuenta del sistema."""
    es_cargo = movimiento.origen_id == cuenta_propia.id
    contraparte = movimiento.destino if es_cargo else movimiento.origen
    return {
        "referencia": movimiento.referencia_operacion,
        "tipo": "cargo" if es_cargo else "abono",
        "monto": movimiento.monto,
        "estado": movimiento.estado,
        "fecha": timezone.localtime(movimiento.fecha),
        "contraparte": numero_de(contraparte),
        "banco_contraparte": contraparte.banco.nombre,
    }


@api_view(["GET"])
@permission_classes([EsSistemaExterno])
def cuenta_propia(request):

    sistema = request.user.sistema_externo
    tarjeta = sistema.tarjeta

    # Paso 2: Responder en JSON
    return Response({
        "numero_cuenta": str(tarjeta.instrumento.id),
        "sistema": sistema.nombre,
        "titular": tarjeta.cliente.nombre,
        "numero_tarjeta": tarjeta.numero_enmascarado,
        "estado": tarjeta.estado,
        "saldo": tarjeta.saldo,
        "moneda": "CLP",
    })



@api_view(["GET"])
@permission_classes([EsSistemaExterno])
def cuenta_propia_saldo(request):
    tarjeta = request.user.sistema_externo.tarjeta
    return Response({
        "numero_cuenta": str(tarjeta.instrumento.id),
        "saldo": tarjeta.saldo,
        "moneda": "CLP",
        "consultado_en": timezone.localtime(),
    })



@api_view(["GET"])
@permission_classes([EsSistemaExterno])
def cuenta_propia_movimientos(request):
    cuenta = request.user.sistema_externo.tarjeta.instrumento


    try:
        limite = min(max(int(request.query_params.get("limite", 10)), 1), 50)
    except ValueError:
        return Response({"limite": ["Debe ser un número entero."]}, status=status.HTTP_400_BAD_REQUEST)


    movimientos = (
        Movimiento.objects.select_related("origen__banco", "destino__banco")
        .filter(Q(origen=cuenta) | Q(destino=cuenta))
        .order_by("-fecha")[:limite]
    )

    lista = []
    for movimiento in movimientos:
        lista.append(datos_movimiento(movimiento, cuenta))

    return Response({"numero_cuenta": str(cuenta.id), "cantidad": len(lista), "movimientos": lista})



@api_view(["POST"])
@permission_classes([EsSistemaExterno])
def transferencias(request):
    origen = request.user.sistema_externo.tarjeta

    # Validar el JSON
    serializer = TransferenciaSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    monto = serializer.validated_data["monto"]

    # Buscar la cuenta destino
    destino = buscar_cuenta(serializer.validated_data["cuenta_destino"])
    if destino is None:
        return Response({"detail": "La cuenta destino no existe."}, status=status.HTTP_404_NOT_FOUND)
    if destino.tarjeta_id == origen.id:
        return Response({"cuenta_destino": ["No puedes transferir a tu propia cuenta."]}, status=status.HTTP_400_BAD_REQUEST)

    # Reglas del negocio (409 = conflicto con el estado actual)
    if origen.estado != "activa" or destino.tarjeta.estado != "activa":
        return Response({"detail": "La cuenta de origen o de destino no está activa."}, status=status.HTTP_409_CONFLICT)

    # Mover el dinero. Todo dentro de una transacción: o se guarda todo o nada
    with transaction.atomic():
        # select_for_update: bloquea la fila mientras revisamos el saldo
        origen = Tarjeta.objects.select_for_update().get(pk=origen.pk)
        if origen.saldo < monto:
            return Response({"detail": f"Saldo insuficiente. Saldo disponible: {origen.saldo}."}, status=status.HTTP_409_CONFLICT)

        Tarjeta.objects.filter(pk=origen.pk).update(saldo=F("saldo") - monto)
        Tarjeta.objects.filter(pk=destino.tarjeta_id).update(saldo=F("saldo") + monto)
        movimiento = Movimiento.objects.create(
            origen=origen.instrumento,
            destino=destino,
            monto=monto,
            estado="completado",
            referencia_operacion="OP-" + uuid.uuid4().hex[:16].upper(),
        )

    origen.refresh_from_db()
    return Response({
        "referencia": movimiento.referencia_operacion,
        "estado": movimiento.estado,
        "monto": movimiento.monto,
        "cuenta_origen": str(origen.instrumento.id),
        "cuenta_destino": str(destino.id),
        "saldo_disponible": origen.saldo,
        "fecha": timezone.localtime(movimiento.fecha),
    }, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([EsSistemaExterno])
def validar_cuenta(request):
    numero = request.query_params.get("cuenta", "").strip()
    if not numero:
        return Response({"cuenta": ["Indica el número de cuenta (?cuenta=...)."]}, status=status.HTTP_400_BAD_REQUEST)

    cuenta = buscar_cuenta(numero)
    if cuenta is None:
        return Response({"cuenta": numero, "valida": False, "motivo": "La cuenta no existe."})
    if cuenta.tarjeta.estado != "activa":
        return Response({"cuenta": numero, "valida": False, "motivo": "La cuenta no está activa."})

    return Response({
        "cuenta": numero,
        "valida": True,
        "titular": ocultar_nombre(cuenta.tarjeta.cliente.nombre),
        "estado": cuenta.tarjeta.estado,
    })



@api_view(["POST"])
@permission_classes([EsSistemaExterno])
def transferencias_entrantes(request):
    sistema = request.user.sistema_externo

    # Validar el JSON
    serializer = TransferenciaEntranteSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    datos = serializer.validated_data

    # La misma referencia no se puede registrar dos veces (evita cobros duplicados)
    if Movimiento.objects.filter(referencia_operacion=datos["referencia"]).exists():
        return Response({"detail": "Esta transferencia ya fue registrada."}, status=status.HTTP_409_CONFLICT)

    # La cuenta destino debe existir y estar activa
    destino = buscar_cuenta(datos["cuenta_destino"])
    if destino is None:
        return Response({"detail": "La cuenta destino no existe."}, status=status.HTTP_404_NOT_FOUND)
    if destino.tarjeta.estado != "activa":
        return Response({"detail": "La cuenta destino no está activa."}, status=status.HTTP_409_CONFLICT)

    # La cuenta de origen es externa: pertenece al banco del sistema que envía
    origen, _ = InstrumentoFinanciero.objects.get_or_create(
        banco=sistema.banco,
        identificador_externo=datos.get("cuenta_origen") or sistema.usuario.username,
        defaults={"tipo": "cuenta_vista", "es_interno": False},
    )

    # Registrar el movimiento y sumar el saldo (todo o nada)
    try:
        with transaction.atomic():
            movimiento = Movimiento.objects.create(
                origen=origen,
                destino=destino,
                monto=datos["monto"],
                estado="completado",
                referencia_operacion=datos["referencia"],
            )
            Tarjeta.objects.filter(pk=destino.tarjeta_id).update(saldo=F("saldo") + datos["monto"])
    except IntegrityError:
        return Response({"detail": "Esta transferencia ya fue registrada."}, status=status.HTTP_409_CONFLICT)

    return Response({
        "referencia": movimiento.referencia_operacion,
        "estado": movimiento.estado,
        "monto": movimiento.monto,
        "cuenta_destino": str(destino.id),
        "fecha": timezone.localtime(movimiento.fecha),
    }, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([EsSistemaExterno])
def transferencia_estado(request, referencia):
    sistema = request.user.sistema_externo
    cuenta = sistema.tarjeta.instrumento

    # Solo puede ver transferencias en las que participa su sistema
    try:
        movimiento = Movimiento.objects.select_related("origen", "destino").get(
            Q(origen__banco=sistema.banco) | Q(destino__banco=sistema.banco)
            | Q(origen=cuenta) | Q(destino=cuenta),
            referencia_operacion=referencia,
        )
    except Movimiento.DoesNotExist:
        return Response({"detail": "Transferencia no encontrada."}, status=status.HTTP_404_NOT_FOUND)

    return Response({
        "referencia": movimiento.referencia_operacion,
        "estado": movimiento.estado,
        "monto": movimiento.monto,
        "cuenta_origen": numero_de(movimiento.origen),
        "cuenta_destino": numero_de(movimiento.destino),
        "fecha": timezone.localtime(movimiento.fecha),
    })
