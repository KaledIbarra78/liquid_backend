# LiquidMX — API de Clientes

API REST para registrar y consultar clientes de una plataforma financiera, construida con **FastAPI**, **Pydantic v2**, **SQLAlchemy 2** y **Alembic**, con una arquitectura por capas que desacopla la lógica de negocio del ORM y de la base de datos.

> **Nota sobre el idioma:** este README está en español, pero el código fuente, los comentarios, los nombres de endpoints, los mensajes de error y los mensajes de commit están en **inglés**, siguiendo el estándar de la industria.

**Inicio rápido (recomendado):** ejecute `docker compose up --build` y abra [`http://localhost:8000/docs`](http://localhost:8000/docs) para probar la API desde el navegador.

---

## Índice

1. [Stack](#stack)
2. [Arquitectura](#arquitectura)
3. [Decisiones de diseño](#decisiones-de-diseño)
4. [Ejecución](#ejecución) (Docker recomendado)
5. [Documentación interactiva (`/docs`)](#documentación-interactiva-docs)
6. [Variables de entorno](#variables-de-entorno)
7. [Pruebas y calidad de código](#pruebas-y-calidad-de-código)
8. [Ejemplos de consumo de la API](#ejemplos-de-consumo-de-la-api)
9. [Estructura del proyecto](#estructura-del-proyecto)

---

## Stack

| Componente | Versión |
|---|---|
| Python | 3.14 |
| FastAPI | 0.165 |
| Pydantic / pydantic-settings | 2.14 / 2.16 |
| SQLAlchemy (síncrono) | 2.1 |
| Alembic | 1.20 |
| SQLite | incluido en Python |
| pytest, ruff, mypy | herramientas de desarrollo |

Las dependencias están fijadas en `requirements.txt` (ejecución) y `requirements-dev.txt` (desarrollo y pruebas).

---

## Arquitectura

El proyecto sigue una arquitectura por capas (*ports and adapters*). Las dependencias siempre apuntan hacia el dominio:

```mermaid
flowchart LR
  subgraph API["api (FastAPI)"]
    R[routers] --> S[schemas]
    R --> D[dependencies]
    H[exception handlers]
  end
  subgraph APP["application"]
    SVC[CustomerService]
  end
  subgraph DOM["domain"]
    E[Customer / CustomerStatus]
    X[Domain exceptions]
    P[[CustomerRepository port]]
  end
  subgraph INFRA["infrastructure"]
    SA[SqlAlchemyCustomerRepository] --> M[ORM model + mapper] --> DB[(SQLite)]
    MEM[InMemoryCustomerRepository]
  end
  R --> SVC --> P
  SVC --> E
  SA -.implements.-> P
  MEM -.implements.-> P
  D --> SA
  D --> MEM
  H --> X
```

| Capa | Responsabilidad | Puede importar |
|---|---|---|
| `domain` | Entidad `Customer`, enum `CustomerStatus`, excepciones de negocio y la interfaz `CustomerRepository`. | Solo la librería estándar. **No** importa FastAPI, Pydantic ni SQLAlchemy. |
| `application` | `CustomerService`: casos de uso (crear, consultar, listar, cambiar estado). | `domain` |
| `infrastructure` | Adaptadores que implementan el puerto: SQLAlchemy (modelo ORM, mapper, sesión) y en memoria. | `domain` |
| `api` | Routers, esquemas Pydantic, inyección de dependencias y traducción de excepciones a HTTP. | `application`, `domain`; `infrastructure` **solo** en `dependencies.py`. |

### Cómo cambiar la implementación de persistencia

El servicio recibe un `CustomerRepository` (clase abstracta) y nunca conoce la implementación concreta. La selección se hace en un único punto, `app/api/dependencies.py`, según la variable `REPOSITORY_BACKEND`:

- `sqlalchemy` (por defecto): SQLite mediante SQLAlchemy. Cambiar a PostgreSQL solo requiere cambiar `DATABASE_URL` e instalar el driver.
- `memory`: diccionario en memoria; los datos se pierden al reiniciar.

Para agregar otra tecnología (por ejemplo MongoDB) basta con crear una clase que implemente `CustomerRepository` y registrarla en `dependencies.py`; el dominio, el servicio y los endpoints no cambian. Las **pruebas de contrato** (`tests/integration/test_customer_repository_contract.py`) se ejecutan contra todas las implementaciones para garantizar que se comportan igual.

---

## Decisiones de diseño

- **IDs UUID4 generados en el dominio.** La identidad no depende de la base de datos (no hay autoincrementales) y los IDs no son predecibles, algo deseable en una plataforma financiera.
- **Normalización de email.** Antes de guardar y de validar la unicidad, el email se recorta y se pasa a minúsculas, por lo que `Juan@Example.com` y `juan@example.com` se consideran duplicados. El formato se valida con `EmailStr` (paquete `email-validator`).
- **Unicidad con doble protección.** El servicio verifica si el email existe para dar un error claro, y además la base de datos tiene un índice único. Si dos peticiones simultáneas pasan la verificación, el repositorio convierte el `IntegrityError` en `EmailAlreadyExistsError` y la API responde `409`.
- **Formato de error único.** Todas las respuestas de error tienen la forma `{"detail": "...", "code": "..."}`. Los errores de validación agregan una lista `errors` con el detalle por campo. El mapeo de excepciones a códigos HTTP vive en un solo módulo (`app/api/errors.py`):

  | Situación | HTTP | `code` |
  |---|---|---|
  | Cliente no encontrado | 404 | `CUSTOMER_NOT_FOUND` |
  | Email duplicado | 409 | `EMAIL_ALREADY_EXISTS` |
  | Body, query o path inválido (email, status, UUID, límites) | 422 | `VALIDATION_ERROR` |
  | Ruta inexistente / método no permitido | 404 / 405 | `HTTP_404` / `HTTP_405` |
  | Error no controlado (sin exponer detalles internos) | 500 | `INTERNAL_ERROR` |

- **Paginación.** `GET /customers` acepta `limit` (1–100, por defecto 50) y `offset` (≥ 0) y responde con `{items, total, limit, offset}`. El orden es por `created_at` (y `id` como desempate) para que la paginación sea determinista.
- **Fechas en UTC.** `created_at` se genera en UTC con zona horaria. SQLite no guarda la zona horaria, así que el mapper la vuelve a asignar al leer.
- **Transiciones de estado libres.** Cualquier estado válido puede cambiar a cualquier otro, como indica el enunciado. Asignar el mismo estado que ya tiene el cliente es idempotente y responde `200`.
- **El cliente siempre nace en `PENDING`.** `POST /customers` rechaza campos desconocidos (por ejemplo `status`) con `422`.
- **`Location` header.** `POST /customers` responde `201 Created` con el header `Location` apuntando al recurso creado.
- **Esquema gestionado por Alembic.** La aplicación no crea tablas al arrancar; el esquema se aplica con `alembic upgrade head`. En las pruebas se usa `create_all` por velocidad y existe una prueba dedicada que ejecuta las migraciones y verifica que el esquema resultante coincide con los modelos ORM.
- **Stack síncrono.** SQLAlchemy síncrono con endpoints `def` (FastAPI los ejecuta en un threadpool). Es suficiente para el alcance y simplifica sesiones y pruebas.

---

## Ejecución

### Opción 1: Docker (recomendada)

Es la forma más sencilla: no requiere instalar Python ni dependencias, y las migraciones se aplican solas. Requisitos: Git y Docker (con Docker Compose).

```bash
git clone <url-del-repositorio> liquid_backend
cd liquid_backend
docker compose up --build
```

- La imagen se basa en `python:3.14-slim` y se ejecuta con un usuario sin privilegios (`appuser`).
- Al arrancar, el entrypoint ejecuta `alembic upgrade head` y después inicia `uvicorn` en el puerto `8000`.
- La base SQLite se guarda en el volumen `customers-data` (`/app/data/app.db`), así que los datos sobreviven a reinicios del contenedor.
- La imagen define un `HEALTHCHECK` contra `GET /health`.

Para ejecutarlo en segundo plano use `docker compose up --build -d`. Para detenerlo y borrar los datos:

```bash
docker compose down -v
```

### Opción 2: entorno local con Python

Útil para desarrollar y para ejecutar las pruebas. Requisitos: Python 3.14 y Git.

#### Windows (PowerShell)

```powershell
git clone <url-del-repositorio> liquid_backend
cd liquid_backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

#### Linux / macOS

```bash
git clone <url-del-repositorio> liquid_backend
cd liquid_backend
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload
```

> Para solo ejecutar la API (sin pruebas) basta con `pip install -r requirements.txt`.

### Documentación interactiva (`/docs`)

Con cualquiera de las dos opciones, la API queda disponible en `http://localhost:8000`. FastAPI genera automáticamente su documentación a partir del código:

- **Swagger UI: [`http://localhost:8000/docs`](http://localhost:8000/docs).** Permite probar todos los endpoints desde el navegador, sin `curl` ni Postman: abra un endpoint, pulse **Try it out**, edite el body o los parámetros de ejemplo y pulse **Execute**. Se muestran la petición enviada, el código HTTP y la respuesta. También documenta los esquemas de request y response, y las respuestas de error (`404`, `409`, `422`) de cada endpoint.
- **ReDoc: [`http://localhost:8000/redoc`](http://localhost:8000/redoc).** La misma documentación en formato de solo lectura.
- **Esquema OpenAPI: [`http://localhost:8000/openapi.json`](http://localhost:8000/openapi.json).** Se puede importar en Postman, Insomnia u otras herramientas.

---

## Variables de entorno

Se pueden definir en el entorno o en un archivo `.env` en la raíz del proyecto.

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./app.db` | URL de SQLAlchemy. La usan tanto la app como Alembic. |
| `REPOSITORY_BACKEND` | `sqlalchemy` | `sqlalchemy` o `memory`. |
| `APP_NAME` | `LiquidMX Customers API` | Título mostrado en la documentación OpenAPI. |

Ejemplo para ejecutar sin base de datos:

```bash
REPOSITORY_BACKEND=memory uvicorn app.main:app
```

```powershell
$env:REPOSITORY_BACKEND = "memory"; uvicorn app.main:app
```

---

## Pruebas y calidad de código

```bash
pytest                 # toda la suite
pytest tests/unit      # solo pruebas unitarias (sin base de datos)
ruff check .           # linter
ruff format --check .  # formato
mypy app tests         # tipado estático (modo strict)
```

La suite incluye 58 pruebas:

- **Unitarias** (`tests/unit`): entidad de dominio y `CustomerService` usando el repositorio en memoria.
- **Integración** (`tests/integration`):
  - Pruebas de la API con `TestClient`. Cada prueba se ejecuta **dos veces**, una por implementación (memoria y SQLite), usando un archivo SQLite temporal por prueba.
  - Pruebas de contrato del repositorio contra ambas implementaciones.
  - Prueba de migraciones: `upgrade head`, comparación del esquema con los modelos y `downgrade base`.

Casos cubiertos, entre otros: creación correcta, email duplicado (incluso con distinto uso de mayúsculas), email inválido, cliente inexistente (`404`), UUID mal formado, status inválido en el body y en el filtro, actualización de status, filtro por status y paginación.

---

## Ejemplos de consumo de la API

La forma más rápida de probar la API es la documentación interactiva en [`/docs`](#documentación-interactiva-docs). Los siguientes ejemplos usan `curl` en bash. En PowerShell use `curl.exe` y escape las comillas dobles del JSON (`'{\"name\":\"Juan\"}'`), o use `Invoke-RestMethod`.

### Health check

```bash
curl http://localhost:8000/health
```

```json
{"status": "ok"}
```

### Crear cliente — `201 Created`

```bash
curl -i -X POST http://localhost:8000/customers \
  -H "Content-Type: application/json" \
  -d '{"name": "Juan Pérez", "email": "juan@example.com"}'
```

```http
HTTP/1.1 201 Created
location: http://localhost:8000/customers/3f2b6c1e-8a4d-4f7e-9b1a-2c5d8e7f6a90
content-type: application/json

{
  "id": "3f2b6c1e-8a4d-4f7e-9b1a-2c5d8e7f6a90",
  "name": "Juan Pérez",
  "email": "juan@example.com",
  "status": "PENDING",
  "created_at": "2026-12-02T17:23:20.052965Z"
}
```

### Email duplicado — `409 Conflict`

```bash
curl -X POST http://localhost:8000/customers \
  -H "Content-Type: application/json" \
  -d '{"name": "Otro", "email": "JUAN@example.com"}'
```

```json
{"detail": "A customer with email 'juan@example.com' already exists.", "code": "EMAIL_ALREADY_EXISTS"}
```

### Email inválido — `422 Unprocessable Content`

```bash
curl -X POST http://localhost:8000/customers \
  -H "Content-Type: application/json" \
  -d '{"name": "Juan", "email": "no-es-un-email"}'
```

```json
{
  "detail": "Request validation failed.",
  "code": "VALIDATION_ERROR",
  "errors": [
    {"loc": ["body", "email"], "msg": "value is not a valid email address: An email address must have an @-sign.", "type": "value_error"}
  ]
}
```

### Listar clientes — `200 OK`

```bash
curl http://localhost:8000/customers
curl "http://localhost:8000/customers?status=ACTIVE"
curl "http://localhost:8000/customers?status=PENDING&limit=10&offset=20"
```

```json
{
  "items": [
    {
      "id": "3f2b6c1e-8a4d-4f7e-9b1a-2c5d8e7f6a90",
      "name": "Juan Pérez",
      "email": "juan@example.com",
      "status": "ACTIVE",
      "created_at": "2026-12-02T17:23:20.052965Z"
    }
  ],
  "total": 1,
  "limit": 50,
  "offset": 0
}
```

Un status no permitido en el filtro (`?status=FOO`) responde `422` con `code: "VALIDATION_ERROR"`.

### Obtener cliente — `200 OK` / `404 Not Found`

```bash
curl http://localhost:8000/customers/3f2b6c1e-8a4d-4f7e-9b1a-2c5d8e7f6a90
```

Si el cliente no existe:

```json
{"detail": "Customer '00000000-0000-4000-8000-000000000000' was not found.", "code": "CUSTOMER_NOT_FOUND"}
```

Un ID que no es UUID (`/customers/abc`) responde `422`.

### Actualizar estado — `200 OK`

```bash
curl -X PATCH http://localhost:8000/customers/3f2b6c1e-8a4d-4f7e-9b1a-2c5d8e7f6a90/status \
  -H "Content-Type: application/json" \
  -d '{"status": "ACTIVE"}'
```

```json
{
  "id": "3f2b6c1e-8a4d-4f7e-9b1a-2c5d8e7f6a90",
  "name": "Juan Pérez",
  "email": "juan@example.com",
  "status": "ACTIVE",
  "created_at": "2026-12-02T17:23:20.052965Z"
}
```

Status inválido — `422`:

```bash
curl -X PATCH http://localhost:8000/customers/3f2b6c1e-8a4d-4f7e-9b1a-2c5d8e7f6a90/status \
  -H "Content-Type: application/json" \
  -d '{"status": "DELETED"}'
```

```json
{
  "detail": "Request validation failed.",
  "code": "VALIDATION_ERROR",
  "errors": [
    {"loc": ["body", "status"], "msg": "Input should be 'ACTIVE', 'PENDING' or 'BLOCKED'", "type": "enum"}
  ]
}
```

---

## Estructura del proyecto

```
liquid_backend/
├── app/
│   ├── main.py                          # Factory create_app()
│   ├── core/
│   │   └── config.py                    # Settings (pydantic-settings)
│   ├── domain/                          # Sin dependencias de frameworks
│   │   ├── customer.py                  # Entidad Customer y CustomerStatus
│   │   ├── exceptions.py                # Errores de negocio
│   │   └── repositories.py              # Puerto CustomerRepository (ABC)
│   ├── application/
│   │   └── customer_service.py          # Casos de uso
│   ├── infrastructure/
│   │   ├── db/
│   │   │   ├── session.py               # Engine y sesiones
│   │   │   ├── models.py                # Modelo ORM
│   │   │   └── mappers.py               # ORM <-> dominio
│   │   └── repositories/
│   │       ├── sqlalchemy_customer_repository.py
│   │       └── in_memory_customer_repository.py
│   └── api/
│       ├── dependencies.py              # Selección del repositorio e inyección
│       ├── errors.py                    # Excepciones -> respuestas HTTP
│       ├── schemas.py                   # Contrato HTTP (Pydantic)
│       └── routers/
│           ├── customers.py
│           └── health.py
├── alembic/                             # Migraciones
├── alembic.ini
├── tests/
│   ├── conftest.py
│   ├── unit/
│   └── integration/
├── docker/entrypoint.sh
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml                       # Configuración de pytest, ruff y mypy
├── requirements.txt
└── requirements-dev.txt
```
