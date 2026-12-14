"""
Crea la cuenta con la que el sistema de un compañero se conecta a mi API /api/v1/.

Uso:
    python3 manage.py crear_integracion <usuario> <clave> "<nombre del sistema>" --tipo bodega --saldo 500000

Crea, todo junto (transaction.atomic):
    1. Un usuario de Django (para que inicie sesión y reciba su JWT).
    2. Un cliente + una tarjeta con su cuenta interna (su "cuenta propia" en mi sistema).
    3. Un banco que lo representa (para registrar las transferencias que me envía).
    4. El registro SistemaExterno que une todo lo anterior.
"""
import random

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from api.models import SistemaExterno
from fidelizacion.models import Banco, Cliente, InstrumentoFinanciero, Tarjeta


def calcular_dv(numero):
    """Dígito verificador de un RUT chileno (módulo 11)."""
    suma = 0
    multiplicador = 2
    for digito in reversed(str(numero)):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def rut_disponible():
    """Genera un RUT empresa (76.xxx.xxx) válido que no exista en la base de datos."""
    while True:
        numero = random.randint(76000000, 77999999)
        rut = f"{numero}-{calcular_dv(numero)}"
        if not Cliente.objects.filter(rut=rut).exists():
            return rut


class Command(BaseCommand):
    help = "Crea la cuenta de integración para el sistema de un compañero"

    def add_arguments(self, parser):
        parser.add_argument("usuario")
        parser.add_argument("clave")
        parser.add_argument("nombre")
        parser.add_argument("--tipo", default="tarjeta", choices=[t[0] for t in SistemaExterno.TIPOS])
        parser.add_argument("--saldo", type=int, default=500000)

    def handle(self, *args, **opciones):
        usuario = opciones["usuario"]

        if User.objects.filter(username=usuario).exists():
            raise CommandError(f"El usuario '{usuario}' ya existe.")

        banco_interno = Banco.objects.filter(codigo="INTERNO").first()
        if banco_interno is None:
            raise CommandError("Primero ejecuta: python3 manage.py seed_banco")

        with transaction.atomic():
            # 1. Usuario de Django
            cuenta_usuario = User.objects.create_user(username=usuario, password=opciones["clave"])

            # 2. Cliente + tarjeta + cuenta interna
            cliente = Cliente.objects.create(
                rut=rut_disponible(),
                nombre=opciones["nombre"],
                email=f"{usuario.lower()}@integracion.local",
            )
            tarjeta = Tarjeta.objects.create(
                cliente=cliente,
                numero_enmascarado="**** **** **** " + str(random.randint(1000, 9999)),
                saldo=opciones["saldo"],
                estado="activa",
            )
            cuenta = InstrumentoFinanciero.objects.create(
                banco=banco_interno,
                tarjeta=tarjeta,
                tipo="tarjeta",
                es_interno=True,
            )

            # 3. Banco que representa al sistema externo
            banco = Banco.objects.create(
                nombre=opciones["nombre"],
                codigo=("EXT-" + usuario.upper())[:30],
            )

            # 4. Unir todo
            SistemaExterno.objects.create(
                usuario=cuenta_usuario,
                nombre=opciones["nombre"],
                tipo=opciones["tipo"],
                tarjeta=tarjeta,
                banco=banco,
            )

        self.stdout.write(self.style.SUCCESS("Cuenta de integración creada correctamente."))
        self.stdout.write(f"  Usuario:          {usuario}")
        self.stdout.write(f"  Número de cuenta: {cuenta.id}")
        self.stdout.write(f"  Saldo inicial:    {tarjeta.saldo}")
        self.stdout.write("Entrégale a tu compañero el usuario, la clave y el número de cuenta.")
