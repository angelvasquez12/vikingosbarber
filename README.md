# Sistema Tarjetas — Programación Backend (INACAP)

Caso semestral **Tarjeta**: gestión de tarjetas, cuentas y movimientos financieros
internos y externos. Backend en **Django + Django REST Framework + JWT** con base de
datos **MySQL**, y frontend en **React**.

| Carpeta | Qué contiene |
| --- | --- |
| `sistema_tarjeta1/` | Proyecto Django (backend) |
| `sistema_tarjeta1/fidelizacion/` | Modelos, administrador propio, CRUD y 20 reportes ORM (Evaluación 3) |
| `sistema_tarjeta1/api/v0/` | **API interna** `/api/v0/`: login JWT y CRUD que consume React |
| `sistema_tarjeta1/api/v1/` | **API de integración** `/api/v1/`: servicios para otros sistemas (proveedor) y consumo de MICRO-STORE (cliente) |
| `frontend_tarjeta/` | Aplicación React (Vite) conectada a `/api/v0/` |
| `templates/`, `static/` | Plantillas y estilos del administrador propio |

---

## 1. Backend Django

Requisitos: Python 3, MySQL en ejecución y una base de datos creada.

```bash
cd sistema_tarjeta1
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Copia `.env.example` como `.env` (en la carpeta raíz del repositorio) y completa tus datos.

```bash
python3 manage.py migrate
python3 manage.py createsuperuser          # usuario administrador (puede eliminar)
python3 manage.py seed_cliente 200         # datos de prueba con Faker
python3 manage.py seed_banco
python3 manage.py seed_tarjeta
python3 manage.py seed_movimiento 500
python3 manage.py runserver 0.0.0.0:8000   # 0.0.0.0 para que tu compañero pueda conectarse
```

- Administrador propio (Evaluación 3): http://127.0.0.1:8000/
- Admin de Django: http://127.0.0.1:8000/admin/
- API interna: http://127.0.0.1:8000/api/v0/
- API de integración: http://127.0.0.1:8000/api/v1/

**Usuarios:** el administrador (`is_staff`) puede hacer todo. Un usuario normal
(créalo desde el administrador propio o el admin de Django) puede listar, crear y
editar, pero **no eliminar** (la API responde `403`).

## 2. Frontend React

Requisito: Node.js 18 o superior.

```bash
cd frontend_tarjeta
npm install
cp .env.example .env      # opcional: cambia VITE_API_URL si Django no está en 127.0.0.1:8000
npm run dev
```

Abre http://localhost:5173 e inicia sesión con un usuario de Django.

## 3. Integración con el sistema del compañero (`/api/v1/`)

### Rol proveedor: darle acceso a mi compañero

Crea una cuenta para su sistema (usuario de Django + su cuenta financiera en mi sistema):

```bash
python3 manage.py crear_integracion usuario_companero ClaveSegura.2026 "Sistema de mi compañero" --tipo tarjeta
```

El comando muestra el **número de cuenta**. Entrégale a tu compañero el usuario, la clave,
ese número y tu dirección: `http://<tu IP>:8000/api/v1/`. Agrega tu IP en `ALLOWED_HOSTS` del `.env`.
`--tipo` puede ser `bodega`, `sucursal`, `transporte` o `tarjeta`.

| N.º | Método | Endpoint | Para quién | Propósito |
| --- | --- | --- | --- | --- |
| 1 | POST | `/api/v1/auth/login/` | Todos | Obtener el JWT (`access` y `refresh`) |
| 2 | GET | `/api/v1/cuentas/propia/` | Bodega, Sucursal, Transporte | Datos de su cuenta en mi sistema |
| 3 | GET | `/api/v1/cuentas/propia/saldo/` | Bodega, Sucursal, Transporte | Saldo disponible |
| 4 | GET | `/api/v1/cuentas/propia/movimientos/?limite=10` | Bodega, Sucursal, Transporte | Últimos movimientos |
| 5 | POST | `/api/v1/transferencias/` | Bodega, Sucursal, Transporte | Pagar a otra cuenta de mi sistema |
| 6 | GET | `/api/v1/cuentas/validacion/?cuenta=<n°>` | Otra Tarjeta | Validar una cuenta antes de transferir |
| 7 | POST | `/api/v1/transferencias/entrantes/` | Otra Tarjeta | Recibir dinero desde otro sistema |
| 8 | GET | `/api/v1/transferencias/<referencia>/estado/` | Otra Tarjeta | Consultar el estado de una transferencia |

Todas (menos el login) piden el encabezado `Authorization: Bearer <access>`.

### Rol cliente: consumir MICRO-STORE (sistema del profesor)

En el `.env`, pon en `INTEGRACION_API_URL` la dirección de la API de MICRO-STORE
(por ejemplo `http://10.38.0.115:5001/api/v1`). Desde React, en **Comprar en MICRO-STORE**,
Django llama con `requests` a:

| N.º | Método | Endpoint de MICRO-STORE | Uso en mi sistema |
| --- | --- | --- | --- |
| 1 | GET | `/api/v1/products/` | Mostrar el catálogo y calcular el total de la compra |
| 2 | POST | `/api/v1/orders/` | Crear el pedido; si se crea, se descuenta el total de la tarjeta y se registra el movimiento |
| 3 | GET | `/api/v1/orders/<tracking_code>/` | Botón "Ver seguimiento" con el estado del pedido |

El código del rol cliente está en `sistema_tarjeta1/api/v1/cliente.py`.

## 4. API interna `/api/v0/` (React)

| Método | Endpoint | Propósito | Código |
| --- | --- | --- | --- |
| POST | `/api/v0/auth/login/` | Iniciar sesión, recibir JWT | 200 / 401 / 429 |
| POST | `/api/v0/auth/refresh/` | Renovar el token `access` | 200 / 401 |
| GET | `/api/v0/auth/me/` | Usuario de la sesión | 200 |
| POST | `/api/v0/auth/logout/` | Cerrar sesión (invalida el refresh) | 200 |
| GET, POST | `/api/v0/clientes/` | Listar (`?search=`, `?page=`) / crear | 200 / 201 / 400 |
| GET, PUT, PATCH, DELETE | `/api/v0/clientes/<id>/` | Ver / editar / eliminar | 200 / 204 / 403 / 404 / 409 |
| GET, POST | `/api/v0/tarjetas/` | Listar (`?estado=`, `?search=`) / crear | 200 / 201 / 400 |
| GET, PUT, PATCH, DELETE | `/api/v0/tarjetas/<id>/` | Ver / editar / eliminar | 200 / 204 / 403 / 404 / 409 |
| GET, POST | `/api/v0/bancos/` y `/api/v0/bancos/<id>/` | CRUD de bancos | |
| GET, POST | `/api/v0/instrumentos/` y `/api/v0/instrumentos/<uuid>/` | CRUD de instrumentos | |
| GET, POST | `/api/v0/movimientos/` y `/api/v0/movimientos/<id>/` | CRUD de movimientos (al editar solo cambia el estado) | |
| GET | `/api/v0/tienda/productos/` | Catálogo de MICRO-STORE | 200 / 503 |
| GET, POST | `/api/v0/tienda/compras/` | Listar / comprar pagando con una tarjeta | 200 / 201 / 400 / 409 / 503 |
| GET | `/api/v0/tienda/compras/<id>/seguimiento/` | Estado del pedido en MICRO-STORE | 200 / 404 / 503 |

## 5. Seguridad aplicada

- JWT con SimpleJWT: `access` de 30 minutos, `refresh` de 1 día, rotación y lista negra al cerrar sesión.
- Máximo 5 intentos de login por minuto (`429`) contra ataques de fuerza bruta.
- Permisos: solo administradores eliminan (`403`); las cuentas de integración solo usan `/api/v1/` y los operadores solo `/api/v0/`.
- Los otros sistemas solo ven su propia cuenta y sus propias transferencias.
- Pagos y transferencias con `transaction.atomic` y `F()` para que el saldo nunca quede a medias; una referencia repetida se rechaza (`409`).
- Errores inesperados responden `500` en JSON sin detalles técnicos.
- `SECRET_KEY`, claves de MySQL y de integración solo en `.env` (no se sube a GitHub). CORS limitado al origen de React.

## Proyecto anterior (Evaluación 1)

La carpeta `vikingcard/` y el `manage.py` de la raíz son el sitio de la Evaluación 1 (VikingCard, sin base de datos).
