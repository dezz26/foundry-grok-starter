import httpx
import pytest
from fastapi.testclient import TestClient
from openai import APIConnectionError, APIStatusError, RateLimitError

from app.main import TOKEN_SCOPE, app


class FakeResponses:
    def __init__(self):
        self.calls = []
        self.error = None
        self.text = "Hello"
        self.status = "completed"

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return type("R", (), {"output_text": self.text, "status": self.status})()


@pytest.fixture
def setup(monkeypatch):
    monkeypatch.setenv("AZURE_ENDPOINT", "https://demo.services.ai.azure.com/")
    monkeypatch.setenv("DEPLOYMENT_NAME", "grok")
    with TestClient(app) as client:
        real = app.state.client
        fake = FakeResponses()
        monkeypatch.setattr(real, "responses", fake, raising=False)
        yield client, fake, real


def http_error(kind, status):
    request = httpx.Request("POST", "https://demo.services.ai.azure.com")
    return kind("secret detail", response=httpx.Response(status, request=request), body=None)


def test_uses_the_foundry_endpoint(setup):
    _, _, real = setup
    assert str(real.base_url) == "https://demo.services.ai.azure.com/openai/v1/"
    assert TOKEN_SCOPE == "https://ai.azure.com/.default"


def test_answers_a_question(setup):
    client, fake, _ = setup
    response = client.post("/api/ask", json={"question": "Hi"})
    assert response.json() == {"answer": "Hello", "complete": True}
    assert fake.calls[0]["model"] == "grok"
    assert fake.calls[0]["max_output_tokens"] == 2000


@pytest.mark.parametrize("question", ["", "x" * 4001])
def test_rejects_bad_questions(setup, question):
    client, fake, _ = setup
    assert client.post("/api/ask", json={"question": question}).status_code == 422
    assert not fake.calls


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (http_error(RateLimitError, 429), 429),
        (http_error(APIStatusError, 403), 502),
        (APIConnectionError(request=httpx.Request("POST", "https://x.example")), 502),
    ],
)
def test_hides_error_details(setup, error, status):
    client, fake, _ = setup
    fake.error = error
    response = client.post("/api/ask", json={"question": "Hi"})
    assert response.status_code == status
    assert "secret" not in response.text


def test_empty_answer_is_an_error(setup):
    client, fake, _ = setup
    fake.text = ""
    assert client.post("/api/ask", json={"question": "Hi"}).status_code == 502


def test_pages_and_headers(setup):
    client, _, _ = setup
    assert client.get("/healthz").json() == {"status": "ok"}
    page = client.get("/")
    assert "Ask Grok on Azure" in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"]
    assert client.get("/static/app.js").status_code == 200
