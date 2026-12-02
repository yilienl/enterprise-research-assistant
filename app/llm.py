import requests
import os
import time
from dotenv import load_dotenv
from openai import (
    OpenAI,
    APIConnectionError,
    APITimeoutError,
    APIStatusError,
    RateLimitError
)
load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/chat"
)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:1.7b")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

client = OpenAI(
    api_key=OPENAI_API_KEY
) if OPENAI_API_KEY else None

def is_retryable_error(error: Exception) -> bool:

    cause = error.__cause__

    if isinstance(
        cause,
        (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            APITimeoutError,
            APIConnectionError,
            RateLimitError
        )
    ):
        return True

    if isinstance(cause, requests.exceptions.HTTPError):
        status_code = (
            cause.response.status_code
            if cause.response is not None
            else None
        )

        return status_code in (429, 500, 502, 503, 504)

    if isinstance(cause, APIStatusError):
        return cause.status_code in (429, 500, 502, 503, 504)

    return False
def generate_with_ollama(
    prompt: str,
    output_format: str = "json"
) -> str:

    if output_format not in ("json", "text"):
        raise ValueError(
            f"Unsupported output format: {output_format}"
        )

    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "stream": False,
        "think": False,
        "options": {
            "num_gpu": 0,
            "num_predict": 2048,
            "temperature": 0
        }
    }

    # Only force JSON when the caller requests structured output.
    if output_format == "json":
        payload["format"] = "json"

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=120
        )

    except requests.exceptions.Timeout as e:
        raise RuntimeError(
            "Ollama request timed out"
        ) from e

    except requests.exceptions.ConnectionError as e:
        raise RuntimeError(
            "Cannot connect to Ollama"
        ) from e

    try:
        response.raise_for_status()

    except requests.exceptions.HTTPError as e:
        raise RuntimeError(
            f"Ollama returned HTTP error: {response.status_code}"
        ) from e

    try:
        data = response.json()
        content = data["message"]["content"]

    except (ValueError, KeyError, TypeError) as e:
        raise RuntimeError(
            "Invalid response format from Ollama"
        ) from e

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError(
            "Ollama returned empty content"
        )

    return content

def generate_with_openai(prompt: str,output_format: str = "json") -> str:
    if output_format not in ("json", "text"):
        raise ValueError(
            f"Unsupported output format: {output_format}")

    if client is None:
        raise RuntimeError(
        "OpenAI API Key is missing. "
        "Please configure OPENAI_API_KEY in .env"
        )

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            **(
                {"response_format": {"type": "json_object"}}
                if output_format == "json"
                else {}
            ),
            timeout=120
        )

    except APITimeoutError as e:
        raise RuntimeError(
            "OpenAI request timed out"
        ) from e

    except APIConnectionError as e:
        raise RuntimeError(
            "Cannot connect to OpenAI API"
        ) from e

    except RateLimitError as e:
        raise RuntimeError(
            "OpenAI rate limit exceeded. Please retry later."
        ) from e

    except APIStatusError as e:
        raise RuntimeError(
            f"OpenAI returned HTTP error: {e.status_code}"
        ) from e

    try:
        content = response.choices[0].message.content

    except (IndexError, AttributeError, TypeError) as e:
        raise RuntimeError(
            "Invalid response format from OpenAI"
        ) from e

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError(
            "OpenAI returned empty content"
        )

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError(
            "OpenAI returned empty content"
        )

    return content

def generate_with_retry(
    generate_func,
    prompt: str,
    max_attempts: int = 3,
    base_delay: int = 1,
    max_delay: int = 8
) -> str:

    for attempt in range(max_attempts):

        try:
            return generate_func(prompt)

        except RuntimeError as e:

            if not is_retryable_error(e):
                raise

            if attempt == max_attempts - 1:
                raise

            delay = min(
                base_delay * (2 ** attempt),
                max_delay
            )

            time.sleep(delay)

    raise RuntimeError("Maximum retry attempts exceeded")


def generate_response(
    prompt: str,
    output_format: str = "json"
) -> str:

    if output_format not in ("json", "text"):
        raise ValueError(
            f"Unsupported output format: {output_format}"
        )

    if LLM_PROVIDER == "ollama":
        return generate_with_retry(
            lambda p: generate_with_ollama(
                p,
                output_format=output_format
            ),
            prompt
        )

    elif LLM_PROVIDER == "openai":
        return generate_with_retry(
            lambda p: generate_with_openai(
                p,
                output_format=output_format
            ),
            prompt
        )

    else:
        raise ValueError(
            f"Unsupported LLM provider: {LLM_PROVIDER}"
        )
def analyze_source(
    title: str,
    url: str,
    snippet: str,
    content: str = None
) -> str:

    source_content = content if content and content.strip() else snippet

    prompt = f"""
    You are an enterprise research assistant.

    Analyze the following research source.

    Title: {title}
    URL: {url}

    Source Content:
    {source_content[:12000]}

    Return a JSON object with exactly these fields:
    {{
        "summary": "A concise summary of the source.",
        "key_findings": [
            "Finding 1",
            "Finding 2"
        ],
        "limitations": [
            "Limitation 1"
        ]
    }}

    Important:
    - Only use information supported by the provided source content.
    - Do not invent facts.
    - If information is insufficient, explicitly state that.
    """

    return generate_response(prompt)