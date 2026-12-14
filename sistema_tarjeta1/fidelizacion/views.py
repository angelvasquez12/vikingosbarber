import uuid
from datetime import date, datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, F, ProtectedError, Q, Sum
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (
    BancoForm,
    ClienteForm,
    InstrumentoExternoForm,
    MovimientoEstadoForm,
    MovimientoForm,
    TarjetaForm,
    UsuarioCrearForm,
    UsuarioEditarForm,
)
from .models import Banco, Cliente, InstrumentoFinanciero, Movimiento, Tarjeta



POR_PAGINA = 25


def paginar(request, consulta):
    """Divide una consulta en páginas de 25 registros (?page=2, ?page=3...)."""
    return Paginator(consulta, POR_PAGINA).get_page(request.GET.get("page"))


def pide_json(request):
    """True si la URL termina en ?format=json"""
    return request.GET.get("format") == "json"



# PARTE 1: AUTENTICACIÓN (iniciar y cerrar sesión)

# 1. (Iniciar sesión)
def iniciar_sesion(request):

    if request.user.is_authenticated:
        return redirect("fidelizacion:panel")

    siguiente = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST":

        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():

            usuario = form.get_user()

            if not usuario.is_staff:
                form.add_error(None, "Este panel es solo para administradores.")
            else:
                login(request, usuario)
                messages.success(request, f"Bienvenido, {usuario.username}.")

                if not url_has_allowed_host_and_scheme(siguiente, allowed_hosts={request.get_host()}):
                    siguiente = reverse("fidelizacion:panel")
                return redirect(siguiente)
    else:
        form = AuthenticationForm(request)

    # Si es GET (o la contraseña era incorrecta): mostrar el formulario
    return render(request, "sistema/login.html", {"form": form, "next": siguiente})


# 2.(Cerrar sesión)
# Solo acepta POST (botón "Cerrar sesión" del menú), así nadie puede cerrarte la sesión con un link.
@require_POST
def cerrar_sesion(request):

    logout(request)


    messages.info(request, "Cerraste sesión correctamente.")
    return redirect("fidelizacion:login")



# PARTE 2: PANEL PRINCIPAL

@login_required
def panel(request):

    contexto = {
        "activo": "panel",
        "total_clientes": Cliente.objects.count(),
        "total_tarjetas": Tarjeta.objects.count(),
        "tarjetas_activas": Tarjeta.objects.filter(estado="activa").count(),
        "total_movimientos": Movimiento.objects.count(),
        "movimientos_pendientes": Movimiento.objects.filter(estado="pendiente").count(),
        "total_bancos": Banco.objects.count(),
        "ultimos_movimientos": Movimiento.objects.select_related(
            "origen__banco", "origen__tarjeta__cliente",
            "destino__banco", "destino__tarjeta__cliente",
        ).order_by("-fecha")[:5],
    }


    return render(request, "sistema/panel.html", contexto)


# PARTE 3: CRUD DE USUARIOS DEL SISTEMA (modelo User de Django)

@login_required
def usuarios_lista(request):
    q = request.GET.get("q", "").strip()
    usuarios = User.objects.all().order_by("username")
    if q:
        usuarios = usuarios.filter(
            Q(username__icontains=q) | Q(first_name__icontains=q)
            | Q(last_name__icontains=q) | Q(email__icontains=q)
        )

    if pide_json(request):
        datos = list(usuarios.values("id", "username", "first_name", "last_name", "email", "is_active"))
        return JsonResponse({"total": len(datos), "usuarios": datos})

    return render(request, "sistema/usuarios_lista.html", {
        "activo": "usuarios",
        "pagina": paginar(request, usuarios),
        "q": q,
    })


# 2. (Crear usuario)
@login_required
def usuario_crear(request):
    if request.method == "POST":

        form = UsuarioCrearForm(request.POST)

        if form.is_valid():
            datos = form.cleaned_data


            usuario = User.objects.create_user(
                username=datos["username"],
                password=datos["password1"],
                first_name=datos["first_name"],
                last_name=datos["last_name"],
                email=datos["email"],
            )
            usuario.is_active = datos["is_active"]
            usuario.save()


            messages.success(request, f"Usuario {usuario.username} creado.")
            return redirect("fidelizacion:usuarios")
    else:
        form = UsuarioCrearForm()

    # Si es GET (o hay errores): mostrar el formulario
    return render(request, "sistema/formulario.html", {
        "activo": "usuarios",
        "form": form,
        "titulo": "Nuevo usuario",
        "volver": "fidelizacion:usuarios",
    })


# 3. (Modificar usuario)
@login_required
def usuario_editar(request, pk):

    usuario = get_object_or_404(User, pk=pk)

    if request.method == "POST":

        form = UsuarioEditarForm(request.POST, instance=usuario)

        if form.is_valid():
            datos = form.cleaned_data

            if usuario == request.user and not datos["is_active"]:
                form.add_error("is_active", "No puedes desactivar tu propio usuario.")
            else:

                usuario.username = datos["username"]
                usuario.first_name = datos["first_name"]
                usuario.last_name = datos["last_name"]
                usuario.email = datos["email"]
                usuario.is_active = datos["is_active"]
                usuario.save()

                messages.success(request, f"Usuario {usuario.username} actualizado.")
                return redirect("fidelizacion:usuarios")
    else:
        form = UsuarioEditarForm(instance=usuario)

    return render(request, "sistema/formulario.html", {
        "activo": "usuarios",
        "form": form,
        "titulo": f"Editar usuario: {usuario.username}",
        "volver": "fidelizacion:usuarios",
    })


# 4. Desactivar / Activar usuario (Un usuario desactivado no puede iniciar sesión).
@login_required
@require_POST
def usuario_activar(request, pk):

    usuario = get_object_or_404(User, pk=pk)

    if usuario == request.user:
        messages.error(request, "No puedes desactivar tu propio usuario.")
    else:

        usuario.is_active = not usuario.is_active
        usuario.save()
        estado = "activado" if usuario.is_active else "desactivado"
        messages.success(request, f"Usuario {usuario.username} {estado}.")

    return redirect("fidelizacion:usuarios")


# 5. (Eliminar usuario)
@login_required
def usuario_eliminar(request, pk):
    usuario = get_object_or_404(User, pk=pk)

    if usuario == request.user:
        messages.error(request, "No puedes eliminar tu propio usuario.")
        return redirect("fidelizacion:usuarios")

    if request.method == "POST":

        nombre = usuario.username
        usuario.delete()


        messages.success(request, f"Usuario {nombre} eliminado.")
        return redirect("fidelizacion:usuarios")

    # Si es GET: mostrar pantalla de confirmación
    return render(request, "sistema/confirmar_eliminar.html", {
        "objeto": usuario,
        "volver": "fidelizacion:usuarios",
    })




# 1. (Listar clientes)
@login_required
def clientes_lista(request):

    q = request.GET.get("q", "").strip()
    clientes = Cliente.objects.annotate(num_tarjetas=Count("tarjetas")).order_by("nombre")
    if q:
        clientes = clientes.filter(
            Q(rut__icontains=q) | Q(nombre__icontains=q) | Q(email__icontains=q)
        )


    if pide_json(request):
        datos = list(clientes.values("id", "rut", "nombre", "email", "activo", "num_tarjetas"))
        return JsonResponse({"total": len(datos), "clientes": datos})


    return render(request, "sistema/clientes_lista.html", {
        "activo": "clientes",
        "pagina": paginar(request, clientes),
        "q": q,
    })


# 2.(Crear cliente)
@login_required
def cliente_crear(request):
    if request.method == "POST":

        form = ClienteForm(request.POST)

        if form.is_valid():
            datos = form.cleaned_data

            cliente = Cliente.objects.create(
                rut=datos["rut"],
                nombre=datos["nombre"],
                email=datos["email"],
                activo=datos["activo"],
            )

            messages.success(request, f"Cliente {cliente.nombre} creado.")
            return redirect("fidelizacion:clientes")
    else:
        form = ClienteForm()

    return render(request, "sistema/formulario.html", {
        "activo": "clientes",
        "form": form,
        "titulo": "Nuevo cliente",
        "volver": "fidelizacion:clientes",
    })


# 3. UPDATE (Modificar cliente)
# Prueba: /clientes/1/editar/
@login_required
def cliente_editar(request, pk):

    cliente = get_object_or_404(Cliente, pk=pk)

    if request.method == "POST":

        form = ClienteForm(request.POST, instance=cliente)

        if form.is_valid():
            datos = form.cleaned_data


            cliente.rut = datos["rut"]
            cliente.nombre = datos["nombre"]
            cliente.email = datos["email"]
            cliente.activo = datos["activo"]
            cliente.save()

            messages.success(request, f"Cliente {cliente.nombre} actualizado.")
            return redirect("fidelizacion:clientes")
    else:
        form = ClienteForm(instance=cliente)

    return render(request, "sistema/formulario.html", {
        "activo": "clientes",
        "form": form,
        "titulo": f"Editar cliente: {cliente.nombre}",
        "volver": "fidelizacion:clientes",
    })


# 4. DELETE (Eliminar cliente)
@login_required
def cliente_eliminar(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)

    if request.method == "POST":

        try:
            nombre = cliente.nombre
            cliente.delete()
            messages.success(request, f"Cliente {nombre} eliminado.")
        except ProtectedError:
            messages.error(
                request,
                "No se puede eliminar: sus tarjetas tienen movimientos registrados. "
                "Desactiva el cliente en su lugar.",
            )


        return redirect("fidelizacion:clientes")


    return render(request, "sistema/confirmar_eliminar.html", {
        "objeto": cliente,
        "volver": "fidelizacion:clientes",
    })


# 1. (Listar bancos)
@login_required
def bancos_lista(request):
   
    bancos = Banco.objects.annotate(num_instrumentos=Count("instrumentos")).order_by("nombre")

    if pide_json(request):
        datos = list(bancos.values("id", "nombre", "codigo", "num_instrumentos"))
        return JsonResponse({"total": len(datos), "bancos": datos})

    return render(request, "sistema/bancos_lista.html", {
        "activo": "bancos",
        "bancos": bancos,
    })


# 2. (Crear banco)
@login_required
def banco_crear(request):
    if request.method == "POST":
        form = BancoForm(request.POST)

        if form.is_valid():
            datos = form.cleaned_data

            banco = Banco.objects.create(
                nombre=datos["nombre"],
                codigo=datos["codigo"],
            )

            messages.success(request, f"Banco {banco.nombre} creado.")
            return redirect("fidelizacion:bancos")
    else:
        form = BancoForm()

    return render(request, "sistema/formulario.html", {
        "activo": "bancos",
        "form": form,
        "titulo": "Nuevo banco",
        "volver": "fidelizacion:bancos",
    })


# (Modificar banco)
@login_required
def banco_editar(request, pk):
    banco = get_object_or_404(Banco, pk=pk)

    if request.method == "POST":
        form = BancoForm(request.POST, instance=banco)

        if form.is_valid():
            datos = form.cleaned_data

            banco.nombre = datos["nombre"]
            banco.codigo = datos["codigo"]
            banco.save()

            messages.success(request, f"Banco {banco.nombre} actualizado.")
            return redirect("fidelizacion:bancos")
    else:
        form = BancoForm(instance=banco)

    return render(request, "sistema/formulario.html", {
        "activo": "bancos",
        "form": form,
        "titulo": f"Editar banco: {banco.nombre}",
        "volver": "fidelizacion:bancos",
    })


# 4. (Eliminar banco)
@login_required
def banco_eliminar(request, pk):
    banco = get_object_or_404(Banco, pk=pk)

    if request.method == "POST":
        try:
            nombre = banco.nombre
            banco.delete()
            messages.success(request, f"Banco {nombre} eliminado.")
        except ProtectedError:
            messages.error(request, "No se puede eliminar: el banco tiene instrumentos financieros asociados.")


        return redirect("fidelizacion:bancos")


    return render(request, "sistema/confirmar_eliminar.html", {
        "objeto": banco,
        "volver": "fidelizacion:bancos",
    })

# 1. READ (Listar tarjetas)
@login_required
def tarjetas_lista(request):

    q = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "")
    tarjetas = Tarjeta.objects.select_related("cliente").order_by("-id")
    if q:
        tarjetas = tarjetas.filter(
            Q(numero_enmascarado__icontains=q)
            | Q(cliente__rut__icontains=q)
            | Q(cliente__nombre__icontains=q)
        )
    if estado:
        tarjetas = tarjetas.filter(estado=estado)


    if pide_json(request):
        datos = list(tarjetas.values("id", "numero_enmascarado", "cliente__rut", "cliente__nombre", "saldo", "estado"))
        return JsonResponse({"total": len(datos), "tarjetas": datos})


    return render(request, "sistema/tarjetas_lista.html", {
        "activo": "tarjetas",
        "pagina": paginar(request, tarjetas),
        "q": q,
        "estado": estado,
        "estados": Tarjeta.ESTADOS,
    })


# 2. CREATE (Crear tarjeta)
@login_required
def tarjeta_crear(request):
    if request.method == "POST":

        form = TarjetaForm(request.POST)

        if form.is_valid():
            datos = form.cleaned_data


            with transaction.atomic():
                tarjeta = Tarjeta.objects.create(
                    cliente=datos["cliente"],
                    numero_enmascarado=datos["numero_enmascarado"],
                    saldo=datos["saldo"],
                    estado=datos["estado"],
                )
                banco_interno, _ = Banco.objects.get_or_create(
                    codigo="INTERNO",
                    defaults={"nombre": "Sistema Tarjetas"},
                )
                InstrumentoFinanciero.objects.create(
                    banco=banco_interno,
                    tarjeta=tarjeta,
                    tipo="tarjeta",
                    es_interno=True,
                )


            messages.success(request, f"Tarjeta {tarjeta.numero_enmascarado} creada.")
            return redirect("fidelizacion:tarjetas")
    else:
        form = TarjetaForm()

    return render(request, "sistema/formulario.html", {
        "activo": "tarjetas",
        "form": form,
        "titulo": "Nueva tarjeta",
        "volver": "fidelizacion:tarjetas",
    })



@login_required
def tarjeta_editar(request, pk):

    tarjeta = get_object_or_404(Tarjeta, pk=pk)

    if request.method == "POST":

        form = TarjetaForm(request.POST, instance=tarjeta)

        if form.is_valid():
            datos = form.cleaned_data

            tarjeta.cliente = datos["cliente"]
            tarjeta.numero_enmascarado = datos["numero_enmascarado"]
            tarjeta.saldo = datos["saldo"]
            tarjeta.estado = datos["estado"]
            tarjeta.save()

            messages.success(request, f"Tarjeta {tarjeta.numero_enmascarado} actualizada.")
            return redirect("fidelizacion:tarjetas")
    else:
        form = TarjetaForm(instance=tarjeta)

    return render(request, "sistema/formulario.html", {
        "activo": "tarjetas",
        "form": form,
        "titulo": f"Editar tarjeta {tarjeta.id}",
        "volver": "fidelizacion:tarjetas",
    })


# 4. (Eliminar tarjeta)
@login_required
def tarjeta_eliminar(request, pk):
    tarjeta = get_object_or_404(Tarjeta, pk=pk)

    if request.method == "POST":
        try:
            numero = tarjeta.numero_enmascarado
            tarjeta.delete()
            messages.success(request, f"Tarjeta {numero} eliminada.")
        except ProtectedError:
            messages.error(
                request,
                "No se puede eliminar: la tarjeta tiene movimientos registrados. "
                "Cambia su estado a bloqueada o inactiva.",
            )

        return redirect("fidelizacion:tarjetas")

    return render(request, "sistema/confirmar_eliminar.html", {
        "objeto": tarjeta,
        "volver": "fidelizacion:tarjetas",
    })


# PARTE 7: CRUD DE INSTRUMENTOS FINANCIEROS
# Los internos se crean solos con cada tarjeta; aquí se administran los externos.

# 1. (Listar instrumentos)
@login_required
def instrumentos_lista(request):

    q = request.GET.get("q", "").strip()
    tipo = request.GET.get("tipo", "")
    instrumentos = InstrumentoFinanciero.objects.select_related(
        "banco", "tarjeta__cliente"
    ).order_by("-creado_en")
    if q:
        instrumentos = instrumentos.filter(
            Q(identificador_externo__icontains=q) | Q(banco__nombre__icontains=q)
        )
    if tipo == "interno":
        instrumentos = instrumentos.filter(es_interno=True)
    elif tipo == "externo":
        instrumentos = instrumentos.filter(es_interno=False)


    if pide_json(request):
        datos = list(instrumentos.values(
            "id", "banco__nombre", "es_interno", "tarjeta_id", "identificador_externo", "tipo", "creado_en"
        ))
        return JsonResponse({"total": len(datos), "instrumentos": datos})


    return render(request, "sistema/instrumentos_lista.html", {
        "activo": "instrumentos",
        "pagina": paginar(request, instrumentos),
        "q": q,
        "tipo": tipo,
    })


# 2. (Crear instrumento externo)
@login_required
def instrumento_crear(request):
    if request.method == "POST":
        form = InstrumentoExternoForm(request.POST)

        if form.is_valid():
            datos = form.cleaned_data

            instrumento = InstrumentoFinanciero.objects.create(
                banco=datos["banco"],
                identificador_externo=datos["identificador_externo"],
                tipo=datos["tipo"],
                es_interno=False,
            )

            messages.success(request, f"Instrumento {instrumento.identificador_externo} creado.")
            return redirect("fidelizacion:instrumentos")
    else:
        form = InstrumentoExternoForm()

    return render(request, "sistema/formulario.html", {
        "activo": "instrumentos",
        "form": form,
        "titulo": "Nuevo instrumento externo",
        "volver": "fidelizacion:instrumentos",
    })


# 3. (Modificar instrumento externo)
@login_required
def instrumento_editar(request, pk):
    instrumento = get_object_or_404(InstrumentoFinanciero, pk=pk)

    if instrumento.es_interno:
        messages.warning(request, "Los instrumentos internos se modifican desde su tarjeta.")
        return redirect("fidelizacion:instrumentos")

    if request.method == "POST":
        form = InstrumentoExternoForm(request.POST, instance=instrumento)

        if form.is_valid():
            datos = form.cleaned_data

            instrumento.banco = datos["banco"]
            instrumento.identificador_externo = datos["identificador_externo"]
            instrumento.tipo = datos["tipo"]
            instrumento.save()

            messages.success(request, "Instrumento actualizado.")
            return redirect("fidelizacion:instrumentos")
    else:
        form = InstrumentoExternoForm(instance=instrumento)

    return render(request, "sistema/formulario.html", {
        "activo": "instrumentos",
        "form": form,
        "titulo": f"Editar instrumento: {instrumento.identificador_externo}",
        "volver": "fidelizacion:instrumentos",
    })


# 4. (Eliminar instrumento externo)
@login_required
def instrumento_eliminar(request, pk):
    instrumento = get_object_or_404(InstrumentoFinanciero, pk=pk)

    if instrumento.es_interno:
        messages.warning(request, "Los instrumentos internos se eliminan junto con su tarjeta.")
        return redirect("fidelizacion:instrumentos")

    if request.method == "POST":
        try:
            instrumento.delete()
            messages.success(request, "Instrumento eliminado.")
        except ProtectedError:
            messages.error(request, "No se puede eliminar: el instrumento tiene movimientos registrados.")

        return redirect("fidelizacion:instrumentos")

    return render(request, "sistema/confirmar_eliminar.html", {
        "objeto": instrumento,
        "volver": "fidelizacion:instrumentos",
    })


# PARTE 8: CRUD DE MOVIMIENTOS

# 1. (Listar movimientos)
@login_required
def movimientos_lista(request):
    q = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "")
    movimientos = Movimiento.objects.select_related(
        "origen__banco", "origen__tarjeta__cliente",
        "destino__banco", "destino__tarjeta__cliente",
    ).order_by("-fecha")
    if q:
        movimientos = movimientos.filter(referencia_operacion__icontains=q)
    if estado:
        movimientos = movimientos.filter(estado=estado)

    if pide_json(request):
        datos = list(movimientos.values(
            "id", "referencia_operacion", "fecha", "origen_id", "destino_id", "monto", "estado"
        ))
        return JsonResponse({"total": len(datos), "movimientos": datos})

    return render(request, "sistema/movimientos_lista.html", {
        "activo": "movimientos",
        "pagina": paginar(request, movimientos),
        "q": q,
        "estado": estado,
        "estados": Movimiento.ESTADOS,
    })


# 2. (Registrar movimiento)
@login_required
def movimiento_crear(request):
    if request.method == "POST":
        form = MovimientoForm(request.POST)

        if form.is_valid():
            datos = form.cleaned_data

            movimiento = Movimiento.objects.create(
                origen=datos["origen"],
                destino=datos["destino"],
                monto=datos["monto"],
                estado=datos["estado"],
                fecha=timezone.now(),
                referencia_operacion="OP-" + uuid.uuid4().hex[:16].upper(),
            )

            messages.success(request, f"Movimiento {movimiento.referencia_operacion} registrado.")
            return redirect("fidelizacion:movimientos")
    else:
        form = MovimientoForm()

    return render(request, "sistema/formulario.html", {
        "activo": "movimientos",
        "form": form,
        "titulo": "Nuevo movimiento",
        "volver": "fidelizacion:movimientos",
    })


# 3. (Cambiar el estado de un movimiento)
@login_required
def movimiento_editar(request, pk):
    movimiento = get_object_or_404(Movimiento, pk=pk)

    if request.method == "POST":
        form = MovimientoEstadoForm(request.POST, instance=movimiento)

        if form.is_valid():
            movimiento.estado = form.cleaned_data["estado"]
            movimiento.save()

            messages.success(request, f"Movimiento {movimiento.referencia_operacion} actualizado.")
            return redirect("fidelizacion:movimientos")
    else:
        form = MovimientoEstadoForm(instance=movimiento)

    return render(request, "sistema/formulario.html", {
        "activo": "movimientos",
        "form": form,
        "titulo": f"Cambiar estado: {movimiento.referencia_operacion}",
        "volver": "fidelizacion:movimientos",
    })


# 4. (Eliminar movimiento)
@login_required
def movimiento_eliminar(request, pk):
    movimiento = get_object_or_404(Movimiento, pk=pk)

    if request.method == "POST":
        referencia = movimiento.referencia_operacion
        movimiento.delete()

        messages.success(request, f"Movimiento {referencia} eliminado.")
        return redirect("fidelizacion:movimientos")

    return render(request, "sistema/confirmar_eliminar.html", {
        "objeto": movimiento,
        "volver": "fidelizacion:movimientos",
    })


# PARTE 9: CONSULTAS DEL ORM (Reportes de la Parte 2)

# Lista de reportes para el menú: número, nivel, pregunta y nombre de su URL
REPORTES = [
    {"numero": 1, "nivel": "Básico", "pregunta": "¿Cuáles son todos los clientes registrados en el sistema?"},
    {"numero": 2, "nivel": "Básico", "pregunta": "¿Cuántas tarjetas se encuentran activas, bloqueadas o inactivas?"},
    {"numero": 3, "nivel": "Básico", "pregunta": "¿Cuáles son las tarjetas asociadas a un cliente seleccionado?"},
    {"numero": 4, "nivel": "Básico", "pregunta": "¿Cuáles son los últimos 10 movimientos registrados?"},
    {"numero": 5, "nivel": "Básico", "pregunta": "¿Cuántos movimientos se han registrado durante el día?"},
    {"numero": 6, "nivel": "Intermedio", "pregunta": "¿Cuáles son los movimientos enviados desde una tarjeta interna específica?"},
    {"numero": 7, "nivel": "Intermedio", "pregunta": "¿Cuáles son los movimientos recibidos por una tarjeta interna específica?"},
    {"numero": 8, "nivel": "Intermedio", "pregunta": "¿Qué movimientos se realizaron durante un rango de fechas?"},
    {"numero": 9, "nivel": "Intermedio", "pregunta": "¿Cuáles son las transferencias realizadas hacia instrumentos financieros de Tenpo?"},
    {"numero": 10, "nivel": "Intermedio", "pregunta": "¿Cuáles son las transferencias recibidas desde instrumentos financieros de MACH?"},
    {"numero": 11, "nivel": "Intermedio", "pregunta": "¿Cuántos movimientos se encuentran pendientes, completados o rechazados?"},
    {"numero": 12, "nivel": "Intermedio", "pregunta": "¿Cuáles son los 10 movimientos con mayor monto registrado?"},
    {"numero": 13, "nivel": "Avanzado", "pregunta": "¿Cuál es el monto total de transferencias enviadas por cada tarjeta interna durante un período?"},
    {"numero": 14, "nivel": "Avanzado", "pregunta": "¿Cuál es el monto total recibido por cada tarjeta interna durante un período?"},
    {"numero": 15, "nivel": "Avanzado", "pregunta": "¿Cuántos movimientos se han realizado entre dos tarjetas internas?"},
    {"numero": 16, "nivel": "Avanzado", "pregunta": "¿Qué institución financiera externa ha recibido la mayor cantidad de transferencias desde el sistema?"},
    {"numero": 17, "nivel": "Avanzado", "pregunta": "¿Qué institución financiera externa ha enviado el mayor monto de dinero hacia tarjetas internas?"},
    {"numero": 18, "nivel": "Análisis", "pregunta": "¿Cuál es el monto promedio de las transferencias completadas durante el último mes?"},
    {"numero": 19, "nivel": "Análisis", "pregunta": "¿Qué porcentaje de los movimientos corresponde a operaciones internas y qué porcentaje a operaciones con instituciones externas?"},
    {"numero": 20, "nivel": "Análisis", "pregunta": "¿Cómo se distribuyen los montos transferidos por mes durante el año seleccionado, diferenciando transferencias internas, entradas externas y salidas externas?"},
]
for r in REPORTES:
    r["url"] = f"fidelizacion:reporte_{r['numero']}"

# Etiqueta y tipo de cada campo de los formularios de reportes
PARAMETROS = {
    "rut": ("RUT del cliente", "text"),
    "tarjeta": ("ID de la tarjeta", "number"),
    "tarjeta_a": ("ID de la tarjeta A", "number"),
    "tarjeta_b": ("ID de la tarjeta B", "number"),
    "desde": ("Desde", "date"),
    "hasta": ("Hasta", "date"),
    "anio": ("Año", "number"),
}



# Filtros reutilizables según el tipo de operación
INTERNA = Q(origen__es_interno=True, destino__es_interno=True)
SALIDA_EXTERNA = Q(origen__es_interno=True, destino__es_interno=False)
ENTRADA_EXTERNA = Q(origen__es_interno=False, destino__es_interno=True)

# Columnas que se muestran en los reportes que listan movimientos
CAMPOS_MOVIMIENTO = (
    "referencia_operacion", "fecha",
    "origen_banco", "origen_detalle",
    "destino_banco", "destino_detalle",
    "monto", "estado",
)
COLUMNAS_MOVIMIENTO = [
    "Referencia", "Fecha",
    "Origen", "Tarjeta / cuenta origen",
    "Destino", "Tarjeta / cuenta destino",
    "Monto", "Estado",
]

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]


# Funciones de apoyo para los reportes
def leer_entero(texto, defecto=0):
    try:
        return int(texto)
    except (TypeError, ValueError):
        return defecto


def leer_fecha(texto, defecto):
    try:
        return datetime.strptime(texto, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return defecto


def inicio_del_dia(fecha):
    """Devuelve las 00:00 de esa fecha, con la zona horaria del proyecto."""
    return timezone.make_aware(datetime.combine(fecha, time.min))


def leer_rango(request):
    """Lee 'desde' y 'hasta' del formulario (por defecto, los últimos 30 días).
    Devuelve dos fechas-hora: desde las 00:00 del primer día
    hasta las 00:00 del día siguiente al último (así se incluye el día completo)."""
    hoy = timezone.localdate()
    desde = leer_fecha(request.GET.get("desde"), hoy - timedelta(days=30))
    hasta = leer_fecha(request.GET.get("hasta"), hoy)
    return inicio_del_dia(desde), inicio_del_dia(hasta) + timedelta(days=1)


def movimientos():
    """Movimientos con columnas extra para mostrarlos en una tabla:
    banco de origen/destino y número de tarjeta o identificador externo.
    Coalesce toma el primer valor que no sea vacío."""
    return Movimiento.objects.annotate(
        origen_banco=F("origen__banco__nombre"),
        origen_detalle=Coalesce("origen__tarjeta__numero_enmascarado", "origen__identificador_externo"),
        destino_banco=F("destino__banco__nombre"),
        destino_detalle=Coalesce("destino__tarjeta__numero_enmascarado", "destino__identificador_externo"),
    )


def valor_por_defecto(nombre):
    hoy = timezone.localdate()
    if nombre == "desde":
        return (hoy - timedelta(days=30)).isoformat()
    if nombre == "hasta":
        return hoy.isoformat()
    if nombre == "anio":
        return hoy.year
    return ""


def responder_reporte(request, numero, datos, columnas, parametros=(), resumen=""):
    """Entrega el resultado de un reporte como página web (HTML)
    o como JSON si la URL termina en ?format=json"""
    reporte = REPORTES[numero - 1]

    if pide_json(request):
        return JsonResponse({
            "pregunta": reporte["pregunta"],
            "resumen": resumen,
            "total": len(datos),
            "resultado": list(datos),
        })

    campos = []
    for nombre in parametros:
        etiqueta, tipo = PARAMETROS[nombre]
        valor = request.GET.get(nombre) or valor_por_defecto(nombre)
        campos.append({"nombre": nombre, "etiqueta": etiqueta, "tipo": tipo, "valor": valor})

    # Si el reporte pide datos, la tabla aparece al presionar "Ver reporte"
    mostrar = not parametros or "ver" in request.GET

    return render(request, "sistema/reporte.html", {
        "activo": "reportes",
        "reporte": reporte,
        "campos": campos,
        "mostrar": mostrar,
        "datos": datos,
        "columnas": columnas,
        "resumen": resumen,
    })


# Menú de reportes
@login_required
def reportes(request):
    return render(request, "sistema/reportes.html", {
        "activo": "reportes",
        "reportes": REPORTES,
    })


# Pregunta 1: ¿Cuáles son todos los clientes registrados en el sistema?
@login_required
def reporte_1(request):
    datos = Cliente.objects.all().order_by("nombre").values(
        "id", 
        "rut", 
        "nombre", 
        "email", 
        "activo"
    )

    return responder_reporte(
        request, 
        1, 
        datos, 
        ["ID", "RUT", "Nombre", "Email", "Activo"]
    )


# Pregunta 2: ¿Cuántas tarjetas se encuentran activas, bloqueadas o inactivas?
@login_required
def reporte_2(request):
    datos = Tarjeta.objects.values("estado").annotate(
        cantidad=Count("id")
    ).order_by("estado")

    return responder_reporte(
        request, 
        2, 
        datos, 
        ["Estado", "Cantidad de tarjetas"]
    )


# Pregunta 3: ¿Cuáles son las tarjetas asociadas a un cliente seleccionado?
@login_required
def reporte_3(request):
    rut = request.GET.get("rut", "").strip()
    datos = Tarjeta.objects.filter(cliente__rut=rut).values(
        "id", 
        "numero_enmascarado", 
        "saldo", 
        "estado"
    )

    return responder_reporte(request, 3, datos,["ID", "Número", "Saldo", "Estado"], ["rut"])


# Pregunta 4: ¿Cuáles son los últimos 10 movimientos registrados?
@login_required
def reporte_4(request):
    datos = movimientos().order_by("-fecha").values(*CAMPOS_MOVIMIENTO)[:10]

    return responder_reporte(request, 4, datos, COLUMNAS_MOVIMIENTO)


# Pregunta 5: ¿Cuántos movimientos se han registrado durante el día?
@login_required
def reporte_5(request):
    hoy = timezone.localdate()
    inicio = inicio_del_dia(hoy)
    cantidad = Movimiento.objects.filter(
        fecha__gte=inicio,
        fecha__lt=inicio + timedelta(days=1),
    ).count()
    datos = [{"dia": hoy, "cantidad": cantidad}]

    return responder_reporte(request, 5, datos, ["Día", "Cantidad de movimientos"])


# Pregunta 6: ¿Cuáles son los movimientos enviados desde una tarjeta interna específica?
@login_required
def reporte_6(request):
    tarjeta_id = leer_entero(request.GET.get("tarjeta"))
    datos = movimientos().filter(
        origen__tarjeta_id=tarjeta_id
    ).order_by("-fecha").values(*CAMPOS_MOVIMIENTO)

    return responder_reporte(
        request, 
        6, 
        datos, 
        COLUMNAS_MOVIMIENTO, 
        ["tarjeta"]
    )


# Pregunta 7 (Intermedio): ¿Cuáles son los movimientos recibidos por una tarjeta interna específica?
# Prueba: /reportes/7/   (JSON: /reportes/7/?format=json)
@login_required
def reporte_7(request):
    tarjeta_id = leer_entero(request.GET.get("tarjeta"))
    datos = movimientos().filter(
        destino__tarjeta_id=tarjeta_id
    ).order_by("-fecha").values(*CAMPOS_MOVIMIENTO)

    return responder_reporte(
        request, 
        7, 
        datos, 
        COLUMNAS_MOVIMIENTO, 
        ["tarjeta"]
    )


# Pregunta 8: ¿Qué movimientos se realizaron durante un rango de fechas?
@login_required
def reporte_8(request):
    # Paso 1: Consultar la base de datos con el ORM
    desde, hasta = leer_rango(request)
    datos = movimientos().filter(
        fecha__gte=desde,
        fecha__lt=hasta,
    ).order_by("fecha").values(*CAMPOS_MOVIMIENTO)

    # Paso 2: Mostrar el resultado (página web o JSON)
    return responder_reporte(
        request, 
        8, 
        datos, 
        COLUMNAS_MOVIMIENTO, 
        ["desde", "hasta"]
    )


# Pregunta 9: ¿Cuáles son las transferencias realizadas hacia instrumentos financieros de Tenpo?
@login_required
def reporte_9(request):
    datos = movimientos().filter(
        destino__banco__codigo="TENPO"
    ).order_by("-fecha").values(*CAMPOS_MOVIMIENTO)

    return responder_reporte(
        request, 
        9, 
        datos, 
        COLUMNAS_MOVIMIENTO
    )


# Pregunta 10: ¿Cuáles son las transferencias recibidas desde instrumentos financieros de MACH?
@login_required
def reporte_10(request):
    datos = movimientos().filter(
        origen__banco__codigo="MACH"
    ).order_by("-fecha").values(*CAMPOS_MOVIMIENTO)

    return responder_reporte(
        request, 
        10, 
        datos, 
        COLUMNAS_MOVIMIENTO
    )


# Pregunta 11 (Intermedio): ¿Cuántos movimientos se encuentran pendientes, completados o rechazados?
@login_required
def reporte_11(request):
    datos = Movimiento.objects.values("estado").annotate(
        cantidad=Count("id")
    ).order_by("estado")

    return responder_reporte(
        request, 
        11, 
        datos, 
        ["Estado", "Cantidad de movimientos"]
    )


# Pregunta 12: ¿Cuáles son los 10 movimientos con mayor monto registrado?
@login_required
def reporte_12(request):
    datos = movimientos().order_by("-monto").values(*CAMPOS_MOVIMIENTO)[:10]

    return responder_reporte(
        request, 
        12, 
        datos, 
        COLUMNAS_MOVIMIENTO
    )


# Pregunta 13: ¿Cuál es el monto total de transferencias enviadas por cada tarjeta interna durante un período? (solo movimientos completados)
@login_required
def reporte_13(request):
    # Paso 1: Consultar la base de datos con el ORM
    desde, hasta = leer_rango(request)
    datos = Movimiento.objects.filter(
        origen__es_interno=True,
        estado="completado",
        fecha__gte=desde,
        fecha__lt=hasta,
    ).values(
        "origen__tarjeta__id",
        "origen__tarjeta__numero_enmascarado",
        "origen__tarjeta__cliente__nombre",
    ).annotate(
        envios=Count("id"),
        total_enviado=Sum("monto"),
    ).order_by("-total_enviado")

    # Paso 2: Mostrar el resultado (página web o JSON)
    return responder_reporte(
        request, 
        13, 
        datos,
        ["ID tarjeta", "Número", "Cliente", "Envíos", "Monto total enviado"],
        ["desde", "hasta"],
    )


# Pregunta 14: ¿Cuál es el monto total recibido por cada tarjeta interna durante un período? (solo movimientos completados)
@login_required
def reporte_14(request):
    desde, hasta = leer_rango(request)
    datos = Movimiento.objects.filter(
        destino__es_interno=True,
        estado="completado",
        fecha__gte=desde,
        fecha__lt=hasta,
    ).values(
        "destino__tarjeta__id",
        "destino__tarjeta__numero_enmascarado",
        "destino__tarjeta__cliente__nombre",
    ).annotate(
        recepciones=Count("id"),
        total_recibido=Sum("monto"),
    ).order_by("-total_recibido")

    # Paso 2: Mostrar el resultado (página web o JSON)
    return responder_reporte(
        request, 
        14, 
        datos,
        ["ID tarjeta", "Número", "Cliente", "Recepciones", "Monto total recibido"],
        ["desde", "hasta"],
    )


# Pregunta 15: ¿Cuántos movimientos se han realizado entre dos tarjetas internas?
@login_required
def reporte_15(request):
    tarjeta_a = leer_entero(request.GET.get("tarjeta_a"))
    tarjeta_b = leer_entero(request.GET.get("tarjeta_b"))

    cantidad = Movimiento.objects.filter(
        Q(origen__tarjeta_id=tarjeta_a, destino__tarjeta_id=tarjeta_b)
        | Q(origen__tarjeta_id=tarjeta_b, destino__tarjeta_id=tarjeta_a)
    ).count()
    total_internos = Movimiento.objects.filter(INTERNA).count()

    datos = [
        {"detalle": f"Entre la tarjeta {tarjeta_a} y la tarjeta {tarjeta_b}", "cantidad": cantidad},
        {"detalle": "Entre cualquier par de tarjetas internas", "cantidad": total_internos},
    ]

    return responder_reporte(
        request, 
        15, 
        datos, 
        ["Movimientos", "Cantidad"], ["tarjeta_a", "tarjeta_b"]
    )


# Pregunta 16: ¿Qué institución financiera externa ha recibido la mayor cantidad de transferencias desde el sistema? (solo completadas)
@login_required
def reporte_16(request):
    datos = Movimiento.objects.filter(
        SALIDA_EXTERNA,
        estado="completado",
    ).values("destino__banco__nombre").annotate(
        transferencias=Count("id")
    ).order_by("-transferencias")
    primero = datos.first()
    resumen = f"La que más recibió: {primero['destino__banco__nombre']}" if primero else ""

    return responder_reporte(
        request, 
        16, 
        datos, 
        ["Institución", "Transferencias recibidas"], 
        resumen=resumen
    )


# Pregunta 17: ¿Qué institución financiera externa ha enviado el mayor monto de dinero hacia tarjetas internas? (solo completadas)
@login_required
def reporte_17(request):
    datos = Movimiento.objects.filter(
        ENTRADA_EXTERNA,
        estado="completado",
    ).values("origen__banco__nombre").annotate(
        monto_total=Sum("monto")
    ).order_by("-monto_total")
    primero = datos.first()
    resumen = f"La que más envió: {primero['origen__banco__nombre']}" if primero else ""

    return responder_reporte(
        request, 
        17, 
        datos, 
        ["Institución", "Monto total enviado"], 
        resumen=resumen
    )


# Pregunta 18: ¿Cuál es el monto promedio de las transferencias completadas durante el último mes? (últimos 30 días)
@login_required
def reporte_18(request):
    hace_un_mes = timezone.now() - timedelta(days=30)
    resultado = Movimiento.objects.filter(
        estado="completado",
        fecha__gte=hace_un_mes,
    ).aggregate(
        cantidad=Count("id"),
        promedio=Avg("monto"),
    )
    datos = [{"periodo": "Últimos 30 días", **resultado}]

    return responder_reporte(
        request, 
        18, 
        datos, 
        ["Período", "Transferencias completadas", "Monto promedio"]
    )


# Pregunta 19: ¿Qué porcentaje de los movimientos corresponde a operaciones internas y qué porcentaje a operaciones con instituciones externas?
@login_required
def reporte_19(request):
    total = Movimiento.objects.count()
    internos = Movimiento.objects.filter(INTERNA).count()
    externos = Movimiento.objects.exclude(INTERNA).count()

    def porcentaje(parte):
        return f"{parte * 100 / total:.1f} %" if total else "0 %"

    datos = [
        {"tipo": "Internas (tarjeta a tarjeta)", "cantidad": internos, "porcentaje": porcentaje(internos)},
        {"tipo": "Con instituciones externas", "cantidad": externos, "porcentaje": porcentaje(externos)},
    ]

    return responder_reporte(
        request, 
        19, 
        datos, 
        ["Tipo de operación", "Cantidad", "Porcentaje"],
        resumen=f"Total de movimientos: {total}",
    )


# Pregunta 20: ¿Cómo se distribuyen los montos transferidos por mes durante el año seleccionado? (solo movimientos completados)
@login_required
def reporte_20(request):
    anio = leer_entero(request.GET.get("anio"), timezone.localdate().year)

    datos = []
    for mes in range(1, 13):
        inicio = inicio_del_dia(date(anio, mes, 1))
        if mes == 12:
            fin = inicio_del_dia(date(anio + 1, 1, 1))
        else:
            fin = inicio_del_dia(date(anio, mes + 1, 1))

        montos = Movimiento.objects.filter(
            estado="completado",
            fecha__gte=inicio,
            fecha__lt=fin,
        ).aggregate(
            internas=Sum("monto", filter=INTERNA),
            entradas_externas=Sum("monto", filter=ENTRADA_EXTERNA),
            salidas_externas=Sum("monto", filter=SALIDA_EXTERNA),
        )
        datos.append({"mes": MESES[mes - 1], **montos})


    return responder_reporte(
        request, 
        20, 
        datos,
        ["Mes", "Transferencias internas", "Entradas externas", "Salidas externas"],
        ["anio"], 
        resumen=f"Año {anio}",
    )
