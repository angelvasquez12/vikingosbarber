from django.core.management.base import BaseCommand
from fidelizacion.models import Cliente, Banco, Tarjeta, InstrumentoFinanciero
from faker import Faker


class Command(BaseCommand):
    help = "Genera TARJETAS de prueba"

    def handle(self, *args, **kwargs):

        fake = Faker("es_CL")

        banco_interno = Banco.objects.filter(codigo="INTERNO").first()

        if banco_interno is None:
            self.stdout.write(
                self.style.ERROR(
                    "Primero ejecuta: python3 manage.py seed_banco"
                )
            )
            return

        clientes = Cliente.objects.filter(tarjetas__isnull=True)

        for cliente in clientes:

            for i in range(fake.random_int(min=1, max=3)):

                if cliente.activo:
                    estado = fake.random_element(
                        elements=["activa"] * 8 + ["bloqueada", "inactiva"]
                    )
                else:
                    estado = "inactiva"

                tarjeta = Tarjeta.objects.create(
                    cliente=cliente,
                    numero_enmascarado="**** **** **** " + fake.numerify("####"),
                    saldo=fake.random_int(min=0, max=2000000),
                    estado=estado
                )

                InstrumentoFinanciero.objects.create(
                    banco=banco_interno,
                    tarjeta=tarjeta,
                    tipo="tarjeta",
                    es_interno=True
                )

        self.stdout.write(
            self.style.SUCCESS(
                "Tarjetas creadas correctamente."
            )
        )