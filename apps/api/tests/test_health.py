import pytest


@pytest.mark.django_db
def test_health_reports_ok_when_database_answers(client):
    response = client.get("/api/v1/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_openapi_schema_is_available(client):
    response = client.get("/api/schema/")

    assert response.status_code == 200
    assert "Ediflow API" in response.content.decode()
