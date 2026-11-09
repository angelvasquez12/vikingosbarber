from django.core.management.base import BaseCommand
from fidelizacion.models import Banco, InstrumentoFinanciero
from faker import Faker


BANCOS = [
    ("Sistema Tarjetas", "INTERNO"),
    ("MACH", "MACH"),
    ("Tenpo", "TENPO"),
    ("BancoEstado", "BESTADO"),
    ("Banco de Chile", "BCHILE"),
    ("Santander", "SANTANDER"),
]


class Command(BaseCommand):
    help = "Genera BANCOS e instrumentos externos de prueba"

    def add_arguments(self, parser):
        parser.add_argument("cantidad", type=int, nargs="?", default=20)

    def handle(self, *args, **options):

        fake = Faker("es_CL")

        cantidad = options["cantidad"]

        for nombre, codigo in BANCOS:

            banco, creado = Banco.objects.get_or_create(
                codigo=codigo,
                defaults={"nombre": nombre}
            )

            if codigo == "INTERNO":
                continue

            instrumentos = []

            for i in range(cantidad):

                instrumentos.append(
                    InstrumentoFinanciero(
                        banco=banco,
                        identificador_externo=codigo + "-" + fake.numerify("##########"),
                        tipo=fake.random_element(elements=["cuenta_vista", "billetera"]),
                        es_interno=False
                    )
                )

            InstrumentoFinanciero.objects.bulk_create(instrumentos)

        self.stdout.write(
            self.style.SUCCESS(
                "Bancos e instrumentos externos creados correctamente."
            )
        )