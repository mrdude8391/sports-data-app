import pytest
from httpx import AsyncClient

from src.main import parse_origins


@pytest.mark.parametrize(
    "raw, expected",
    [
        (None, []),
        ("", []),
        ("http://localhost:5173", ["http://localhost:5173"]),
        (
            " http://localhost:5173 , https://app.example.com/ ,, ",
            ["http://localhost:5173", "https://app.example.com"],
        ),
        ('"http://10.0.0.29:5173"', ["http://10.0.0.29:5173"]),
    ],
)
def test_parse_origins(raw, expected):
    assert parse_origins(raw) == expected


@pytest.mark.anyio
async def test_health_ok(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
