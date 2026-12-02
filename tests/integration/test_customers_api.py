import uuid
from typing import Any

from fastapi.testclient import TestClient


def create(client: TestClient, name: str = "Juan Pérez", email: str = "juan@example.com") -> Any:
    response = client.post("/customers", json={"name": name, "email": email})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_customer(client: TestClient) -> None:
    response = client.post("/customers", json={"name": "Juan Pérez", "email": "Juan@Example.com"})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Juan Pérez"
    assert body["email"] == "juan@example.com"
    assert body["status"] == "PENDING"
    assert uuid.UUID(body["id"])
    assert body["created_at"]
    assert response.headers["Location"].endswith(f"/customers/{body['id']}")


def test_create_customer_with_duplicate_email_returns_409(client: TestClient) -> None:
    create(client, email="juan@example.com")

    response = client.post("/customers", json={"name": "Otro", "email": "JUAN@example.com"})

    assert response.status_code == 409
    assert response.json()["code"] == "EMAIL_ALREADY_EXISTS"


def test_create_customer_with_invalid_email_returns_422(client: TestClient) -> None:
    response = client.post("/customers", json={"name": "Juan", "email": "not-an-email"})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["errors"][0]["loc"] == ["body", "email"]


def test_create_customer_with_blank_name_returns_422(client: TestClient) -> None:
    response = client.post("/customers", json={"name": "   ", "email": "juan@example.com"})

    assert response.status_code == 422


def test_create_customer_cannot_set_status(client: TestClient) -> None:
    response = client.post(
        "/customers",
        json={"name": "Juan", "email": "juan@example.com", "status": "ACTIVE"},
    )

    assert response.status_code == 422


def test_get_customer(client: TestClient) -> None:
    created = create(client)

    response = client.get(f"/customers/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_customer_returns_404(client: TestClient) -> None:
    response = client.get(f"/customers/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json()["code"] == "CUSTOMER_NOT_FOUND"


def test_get_customer_with_malformed_id_returns_422(client: TestClient) -> None:
    response = client.get("/customers/not-a-uuid")

    assert response.status_code == 422


def test_update_status(client: TestClient) -> None:
    created = create(client)

    response = client.patch(f"/customers/{created['id']}/status", json={"status": "ACTIVE"})

    assert response.status_code == 200
    assert response.json()["status"] == "ACTIVE"
    assert client.get(f"/customers/{created['id']}").json()["status"] == "ACTIVE"


def test_update_status_with_invalid_value_returns_422(client: TestClient) -> None:
    created = create(client)

    response = client.patch(f"/customers/{created['id']}/status", json={"status": "DELETED"})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_update_status_of_unknown_customer_returns_404(client: TestClient) -> None:
    response = client.patch(f"/customers/{uuid.uuid4()}/status", json={"status": "ACTIVE"})

    assert response.status_code == 404


def test_list_customers_with_status_filter(client: TestClient) -> None:
    first = create(client, email="a@example.com")
    create(client, email="b@example.com")
    client.patch(f"/customers/{first['id']}/status", json={"status": "ACTIVE"})

    response = client.get("/customers", params={"status": "ACTIVE"})

    assert response.status_code == 200
    body = response.json()
    assert [c["id"] for c in body["items"]] == [first["id"]]
    assert body["total"] == 1


def test_list_customers_with_invalid_status_returns_422(client: TestClient) -> None:
    response = client.get("/customers", params={"status": "FOO"})

    assert response.status_code == 422


def test_list_customers_pagination(client: TestClient) -> None:
    ids = [create(client, email=f"c{i}@example.com")["id"] for i in range(3)]

    response = client.get("/customers", params={"limit": 2, "offset": 1})

    body = response.json()
    assert [c["id"] for c in body["items"]] == ids[1:3]
    assert (body["total"], body["limit"], body["offset"]) == (3, 2, 1)


def test_list_customers_rejects_limit_over_max(client: TestClient) -> None:
    assert client.get("/customers", params={"limit": 101}).status_code == 422


def test_unknown_route_uses_error_format(client: TestClient) -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found", "code": "HTTP_404"}
