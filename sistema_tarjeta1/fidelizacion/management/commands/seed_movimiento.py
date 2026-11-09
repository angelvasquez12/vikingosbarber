from django.core.management.base import BaseCommand
from django.utils import timezone
from fidelizacion.models import InstrumentoFinanciero, Movimiento
from faker import Faker
import uuid


class Command(BaseCommand):
    help = "Genera MOVIMIENTOS de prueba"

    def add_arguments(self, parser):
        parser.add_argument("cantidad", type=int, nargs="?", default=500)

    def handle(self, *args, **options):

        fake = Faker("es_CL")

        cantidad = options["cantidad"]
        zona = timezone.get_current_timezone()

        internos = list(
            InstrumentoFinanciero.objects.filter(es_interno=True)
            .values_list("id", flat=True)
        )
        externos = list(
            InstrumentoFinanciero.objects.filter(es_interno=False)
            .values_list("id", flat=True)
        )

        if len(internos) < 2 or len(externos) < 1:
            self.stdout.write(
                self.style.ERROR(
                    "Primero ejecuta seed_cliente, seed_banco y seed_tarjeta"
                )
            )
            return

        movimientos = []

        for i in range(cantidad):

            tipo = fake.random_element(
                elements=["interna", "interna", "salida", "entrada"]
            )

            if tipo == "interna":
                origen, destino = fake.random_elements(
                    elements=internos, length=2, unique=True
                )
            elif tipo == "salida":
                origen = fake.random_element(elements=internos)
                destino = fake.random_element(elements=externos)
            else:
                origen = fake.random_element(elements=externos)
                destino = fake.random_element(elements=internos)

            movimientos.append(
                Movimiento(
                    origen_id=origen,
                    destino_id=destino,
                    monto=fake.random_int(min=1000, max=500000),
                    fecha=fake.date_time_between(
                        start_date="-1y",
                        end_date="now",
                        tzinfo=zona
                    ),
                    estado=fake.random_element(
                        elements=["completado"] * 7 + ["pendiente"] * 2 + ["rechazado"]
                    ),
                    referencia_operacion="OP-" + uuid.uuid4().hex[:16].upper()
                )
            )

        Movimiento.objects.bulk_create(movimientos, batch_size=1000)

        self.stdout.write(
            self.style.SUCCESS(
                f"{cantidad} movimientos creados correctamente."
            )
        )