from collections.abc import Sequence

from openai import OpenAI

from app.settings import get_settings


def _client() -> OpenAI:
    settings = get_settings()
    kwargs: dict[str, object] = {
        "api_key": settings.openai_api_key,
        "timeout": settings.openai_timeout_seconds,
    }
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
    return OpenAI(**kwargs)


def embed_texts(texts: Sequence[str]) -> list[list[float]]:
    if not texts:
        return []

    settings = get_settings()
    response = _client().embeddings.create(model=settings.openai_embed_model, input=list(texts))
    return [item.embedding for item in response.data]


def embed_text(text: str) -> list[float]:
    vectors = embed_texts([text])
    return vectors[0]
