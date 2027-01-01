"""A small web app that answers questions with Grok on Microsoft Foundry."""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from azure.identity.aio import DefaultAzureCredential, get_bearer_token_provider
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import APIConnectionError, APIStatusError, AsyncOpenAI, RateLimitError
from pydantic import BaseModel, Field

STATIC = Path(__file__).parent / "static"
TOKEN_SCOPE = "https://ai.azure.com/.default"
MAX_OUTPUT_TOKENS = 2000
INSTRUCTIONS = (
    "You are a helpful assistant. Answer in plain English and keep it short. "
    "Say so when you are not sure."
)

log = logging.getLogger("grok-app")


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class Answer(BaseModel):
    answer: str
    complete: bool


@asynccontextmanager
async def lifespan(app: FastAPI):
    # On Azure this uses the app's managed identity. On your computer it uses "az login".
    credential = DefaultAzureCredential()
    app.state.deployment = os.environ["DEPLOYMENT_NAME"]
    app.state.client = AsyncOpenAI(
        base_url=f"{os.environ['AZURE_ENDPOINT'].rstrip('/')}/openai/v1",
        api_key=get_bearer_token_provider(credential, TOKEN_SCOPE),
        timeout=120,
        max_retries=2,
    )
    yield
    await app.state.client.close()
    await credential.close()


app = FastAPI(title="Foundry Grok starter", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.post("/api/ask")
async def ask(body: Question, request: Request) -> Answer:
    # Questions and answers are never logged, only the kind of failure.
    try:
        response = await request.app.state.client.responses.create(
            model=request.app.state.deployment,
            instructions=INSTRUCTIONS,
            input=body.question,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
    except RateLimitError:
        log.warning("model rate limit reached")
        raise HTTPException(429, "Grok is busy. Try again in a minute.") from None
    except APIStatusError as error:
        log.error("model call failed with status %s", error.status_code)
        raise HTTPException(502, "Grok could not answer.") from None
    except APIConnectionError:
        log.error("could not reach the model endpoint")
        raise HTTPException(502, "The app could not reach Grok.") from None
    if not response.output_text:
        raise HTTPException(502, "Grok returned no answer. Try a shorter question.")
    return Answer(answer=response.output_text, complete=response.status == "completed")


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
