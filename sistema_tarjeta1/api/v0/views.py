
import uuid
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import F, ProtectedError, Q
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from fidelizacion.models import Banco, Cliente, InstrumentoFinanciero, Movimiento, Tarjeta

from ..permisos import EsOperador
from ..v1 import cliente
from ..v1.cliente import ErrorIntegracion
from .serializers import (
    BancoSerializer,
    ClienteSerializer,
    CompraSerializer,
    InstrumentoFinancieroSerializer,
    MovimientoEstadoSerializer,
    MovimientoSerializer,
    TarjetaSerializer,
)


def paginar(request, consulta, serializer_class):
    """Divide una consulta en páginas de 20 (?page=2) y la responde en JSON:
    {"count": total, "next": url, "previous": url, "results": [...]}"""
    paginador = PageNumberPagination()
    pagina = paginador.paginate_queryset(consulta, request)
    serializer = serializer_class(pagina, many=True)
    return paginador.get_paginated_response(serializer.data)


def no_encontrado(nombre):
    return Response({"detail": f"{nombre} no encontrado."}, status=status.HTTP_404_NOT_FOUND)





class LoginThrottle(AnonRateThrottle):
    """Máximo 5 intentos de login por minuto desde la misma IP
    (frena ataques de fuerza bruta contra las contraseñas)."""
    scope = "login"


class LoginView(TokenObtainPairView):
    throttle_classes = [LoginThrottle]


@api_view(["GET"])
@permission_classes([EsOperador])
def usuario_actual(request):
    usuario = request.user
    return Response({
        "id": usuario.id,
        "username": usuario.username,
        "nombre": usuario.get_full_name(),
        "rol": "administrador" if usuario.is_staff else "operador",
    })



@api_view(["POST"])
def logout_view(request):
    refresh = request.data.get("refresh")
    if not refresh:
        return Response({"refresh": ["Falta el token refresh."]}, status=status.HTTP_400_BAD_REQUEST)

    try:
        RefreshToken(refresh).blacklist()
    except TokenError:
        return Response({"detail": "Token no válido o sesión ya cerrada."}, status=status.HTTP_400_BAD_REQUEST)

    return Response({"mensaje": "Sesión cerrada correctamente."})



@api_view(["GET", "POST"])
@permission_classes([EsOperador])
def clientes_lista(request):
    if request.method == "GET":
        # Consultar con el ORM (con buscador opcional ?search=)
        clientes = Cliente.objects.all().order_by("nombre")
        busqueda = request.query_params.get("search", "").strip()
        if busqueda:
            clientes = clientes.filter(
                Q(rut__icontains=busqueda) | Q(nombre__icontains=busqueda) | Q(email__icontains=busqueda)
            )
        # Responder en JSON, de 20 en 20
        return paginar(request, clientes, ClienteSerializer)

    # POST
    # Validar los datos (RUT, nombre, email)
    serializer = ClienteSerializer(data=request.data)
    if serializer.is_valid():
        # Guardar en la base de datos con el ORM
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([EsOperador])
def cliente_detalle(request, pk):
    # Buscar el cliente o responder 404
    try:
        cliente_db = Cliente.objects.get(pk=pk)
    except Cliente.DoesNotExist:
        return no_encontrado("Cliente")

    if request.method == "GET":
        return Response(ClienteSerializer(cliente_db).data)

    if request.method in ("PUT", "PATCH"):
        # Validar los cambios (PATCH permite mandar solo algunos campos)
        serializer = ClienteSerializer(cliente_db, data=request.data, partial=(request.method == "PATCH"))
        if serializer.is_valid():
            # Guardar con el ORM
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # si sus tarjetas tienen movimientos, la base de datos no deja borrarlo (PROTECT)
    try:
        cliente_db.delete()
    except ProtectedError:
        return Response(
            {"detail": "No se puede eliminar: sus tarjetas tienen movimientos. Desactívalo en su lugar."},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)




@api_view(["GET", "POST"])
@permission_classes([EsOperador])
def bancos_lista(request):
    if request.method == "GET":
        bancos = Banco.objects.all().order_by("nombre")
        return paginar(request, bancos, BancoSerializer)

    serializer = BancoSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([EsOperador])
def banco_detalle(request, pk):
    try:
        banco = Banco.objects.get(pk=pk)
    except Banco.DoesNotExist:
        return no_encontrado("Banco")

    if request.method == "GET":
        return Response(BancoSerializer(banco).data)

    if request.method in ("PUT", "PATCH"):
        serializer = BancoSerializer(banco, data=request.data, partial=(request.method == "PATCH"))
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        banco.delete()
    except ProtectedError:
        return Response(
            {"detail": "No se puede eliminar: el banco tiene instrumentos financieros asociados."},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)



@api_view(["GET", "POST"])
@permission_classes([EsOperador])
def tarjetas_lista(request):
    if request.method == "GET":
        # select_related trae al cliente y al instrumento en la misma consulta
        tarjetas = Tarjeta.objects.select_related("cliente", "instrumento").order_by("-id")
        estado = request.query_params.get("estado")
        id_cliente = request.query_params.get("cliente")
        busqueda = request.query_params.get("search", "").strip()
        if estado:
            tarjetas = tarjetas.filter(estado=estado)
        if id_cliente:
            tarjetas = tarjetas.filter(cliente_id=id_cliente)
        if busqueda:
            tarjetas = tarjetas.filter(
                Q(cliente__nombre__icontains=busqueda) | Q(cliente__rut__icontains=busqueda)
                | Q(numero_enmascarado__icontains=busqueda)
            )
        return paginar(request, tarjetas, TarjetaSerializer)

    serializer = TarjetaSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([EsOperador])
def tarjeta_detalle(request, pk):
    try:
        tarjeta = Tarjeta.objects.select_related("cliente", "instrumento").get(pk=pk)
    except Tarjeta.DoesNotExist:
        return no_encontrado("Tarjeta")

    if request.method == "GET":
        return Response(TarjetaSerializer(tarjeta).data)

    if request.method in ("PUT", "PATCH"):
        serializer = TarjetaSerializer(tarjeta, data=request.data, partial=(request.method == "PATCH"))
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        tarjeta.delete()
    except ProtectedError:
        return Response(
            {"detail": "No se puede eliminar: la tarjeta tiene movimientos o pertenece a un sistema externo. Cambia su estado a bloqueada o inactiva."},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)



@api_view(["GET", "POST"])
@permission_classes([EsOperador])
def instrumentos_lista(request):
    if request.method == "GET":
        instrumentos = InstrumentoFinanciero.objects.select_related("banco").order_by("-creado_en")
        tipo = request.query_params.get("tipo")
        if tipo == "interno":
            instrumentos = instrumentos.filter(es_interno=True)
        elif tipo == "externo":
            instrumentos = instrumentos.filter(es_interno=False)
        return paginar(request, instrumentos, InstrumentoFinancieroSerializer)

    serializer = InstrumentoFinancieroSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([EsOperador])
def instrumento_detalle(request, pk):
    try:
        instrumento = InstrumentoFinanciero.objects.select_related("banco").get(pk=pk)
    except InstrumentoFinanciero.DoesNotExist:
        return no_encontrado("Instrumento")

    if request.method == "GET":
        return Response(InstrumentoFinancieroSerializer(instrumento).data)

    if instrumento.es_interno:
        return Response(
            {"detail": "Los instrumentos internos se modifican o eliminan junto con su tarjeta."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if request.method in ("PUT", "PATCH"):
        serializer = InstrumentoFinancieroSerializer(instrumento, data=request.data, partial=(request.method == "PATCH"))
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    try:
        instrumento.delete()
    except ProtectedError:
        return Response(
            {"detail": "No se puede eliminar: el instrumento tiene movimientos registrados."},
            status=status.HTTP_409_CONFLICT,
        )
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET", "POST"])
@permission_classes([EsOperador])
def movimientos_lista(request):
    if request.method == "GET":
        movimientos = Movimiento.objects.select_related("origen__banco", "destino__banco").order_by("-fecha")
        estado = request.query_params.get("estado")
        tarjeta = request.query_params.get("tarjeta")
        if estado:
            movimientos = movimientos.filter(estado=estado)
        if tarjeta:

            movimientos = movimientos.filter(Q(origen__tarjeta_id=tarjeta) | Q(destino__tarjeta_id=tarjeta))
        return paginar(request, movimientos, MovimientoSerializer)

    serializer = MovimientoSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([EsOperador])
def movimiento_detalle(request, pk):
    try:
        movimiento = Movimiento.objects.select_related("origen__banco", "destino__banco").get(pk=pk)
    except Movimiento.DoesNotExist:
        return no_encontrado("Movimiento")

    if request.method == "GET":
        return Response(MovimientoSerializer(movimiento).data)

    if request.method in ("PUT", "PATCH"):
        serializer = MovimientoEstadoSerializer(movimiento, data=request.data, partial=(request.method == "PATCH"))
        if serializer.is_valid():
            serializer.save()
            return Response(MovimientoSerializer(movimiento).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    movimiento.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)



def banco_tienda():
    """MICRO-STORE se registra como un Banco más en mi base de datos."""
    banco, _ = Banco.objects.get_or_create(
        codigo=settings.INTEGRACION_CODIGO,
        defaults={"nombre": settings.INTEGRACION_NOMBRE},
    )
    return banco



@api_view(["GET"])
@permission_classes([EsOperador])
def tienda_productos(request):
    try:
        productos = cliente.listar_productos()
    except ErrorIntegracion as error:
        return Response({"detail": error.mensaje}, status=error.status)

    lista = []
    for producto in productos:
        lista.append({
            "id": producto.get("id"),
            "sku": producto.get("sku"),
            "nombre": producto.get("name"),
            "categoria": producto.get("category_name"),
            "precio": producto.get("price"),
            "stock": producto.get("stock"),
        })
    return Response(lista)


# Listar compras y comprar pagando con una tarjeta
# GET  /api/v0/tienda/compras/
@api_view(["GET", "POST"])
@permission_classes([EsOperador])
def tienda_compras(request):
    banco = banco_tienda()

    if request.method == "GET":
        compras = (
            Movimiento.objects.select_related("origen__banco", "destino__banco")
            .filter(destino__banco=banco)
            .order_by("-fecha")
        )
        return paginar(request, compras, MovimientoSerializer)

    serializer = CompraSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    tarjeta = serializer.validated_data["tarjeta"]
    items = serializer.validated_data["items"]

    try:
        catalogo = cliente.listar_productos()
    except ErrorIntegracion as error:
        return Response({"detail": error.mensaje}, status=error.status)

    precios = {}
    for producto in catalogo:
        precios[producto["id"]] = Decimal(str(producto["price"]))

    total_estimado = Decimal("0")
    for item in items:
        if item["product_id"] not in precios:
            return Response({"items": [f"El producto {item['product_id']} no existe en la tienda."]},
                            status=status.HTTP_400_BAD_REQUEST)
        total_estimado += precios[item["product_id"]] * item["quantity"]

    if tarjeta.saldo < total_estimado:
        return Response({"tarjeta": [f"Saldo insuficiente. Total: {total_estimado}, saldo: {tarjeta.saldo}."]},
                        status=status.HTTP_400_BAD_REQUEST)

    try:
        codigo, pedido = cliente.crear_pedido(items)
    except ErrorIntegracion as error:
        return Response({"detail": error.mensaje}, status=error.status)

    if codigo not in (200, 201):
        return Response({"detail": f"MICRO-STORE rechazó el pedido: {pedido.get('detail', '')}"},
                        status=status.HTTP_409_CONFLICT)

    total = Decimal(str(pedido["total"]))
    with transaction.atomic():
        destino = InstrumentoFinanciero.objects.create(
            banco=banco,
            identificador_externo=pedido["tracking_code"],  # código de seguimiento del pedido
            tipo="cuenta_vista",
            es_interno=False,
        )
        movimiento = Movimiento.objects.create(
            origen=tarjeta.instrumento,
            destino=destino,
            monto=total,
            estado="completado",
            referencia_operacion="OP-" + uuid.uuid4().hex[:16].upper(),
        )
        Tarjeta.objects.filter(pk=tarjeta.pk).update(saldo=F("saldo") - total)

    return Response(
        {"movimiento": MovimientoSerializer(movimiento).data, "pedido": pedido},
        status=status.HTTP_201_CREATED,
    )


# Seguimiento de un pedido en MICRO-STORE
# GET /api/v0/tienda/compras/7/seguimiento/
@api_view(["GET"])
@permission_classes([EsOperador])
def tienda_seguimiento(request, pk):
    try:
        compra = Movimiento.objects.select_related("destino__banco").get(
            pk=pk, destino__banco__codigo=settings.INTEGRACION_CODIGO
        )
    except Movimiento.DoesNotExist:
        return no_encontrado("Compra")

    try:
        pedido = cliente.consultar_pedido(compra.destino.identificador_externo)
    except ErrorIntegracion as error:
        return Response({"detail": error.mensaje}, status=error.status)

    return Response({"movimiento": MovimientoSerializer(compra).data, "pedido": pedido})
