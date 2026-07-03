from __future__ import annotations

import json
import logging
import re
from typing import Any, TypeVar

from openai import BadRequestError, OpenAI
from pydantic import BaseModel, ValidationError
from tenacity import before_sleep_log, retry, retry_if_exception, stop_after_attempt, wait_exponential

from src.config import Settings
from src.extraccion_limpieza.pdf_utils import data_url
from src.extraccion_limpieza.schemas import DocumentStructure, PageExtraction

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class InvalidModelResponse(RuntimeError):
    pass


class OpenAIExtractionClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=settings.request_timeout)

    def extract_page_from_image(self, prompt: str, image_png: bytes) -> PageExtraction:
        return self._with_retries(
            lambda: self._responses_json(
                prompt=prompt,
                schema=PageExtraction,
                content=[
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": data_url("image/png", image_png)},
                ],
            )
        )

    def extract_page_from_pdf(self, prompt: str, page_pdf: bytes) -> PageExtraction:
        return self._with_retries(
            lambda: self._responses_json(
                prompt=prompt,
                schema=PageExtraction,
                content=[
                    {"type": "input_text", "text": prompt},
                    {
                        "type": "input_file",
                        "filename": "page.pdf",
                        "file_data": data_url("application/pdf", page_pdf),
                    },
                ],
            )
        )

    def analyze_structure(self, prompt: str) -> DocumentStructure:
        return self._with_retries(
            lambda: self._responses_json(
                prompt=prompt,
                schema=DocumentStructure,
                content=[{"type": "input_text", "text": prompt}],
            )
        )

    def canonicalize_document(self, prompt: str) -> str:
        return self._with_retries(lambda: self._responses_text(prompt))

    def _with_retries(self, fn):
        @retry(
            stop=stop_after_attempt(self.settings.max_retries),
            wait=wait_exponential(multiplier=2, min=2, max=30),
            retry=retry_if_exception(_should_retry_openai_error),
            before_sleep=before_sleep_log(logger, logging.WARNING),
            reraise=True,
        )
        def wrapped():
            return fn()

        return wrapped()

    def _responses_json(self, prompt: str, schema: type[T], content: list[dict[str, Any]]) -> T:
        response = self.client.responses.parse(
            model=self.settings.extraction_model,
            input=[{"role": "user", "content": content}],
            text_format=schema,
        )
        parsed = getattr(response, "output_parsed", None)
        if parsed is not None:
            return parsed

        text = getattr(response, "output_text", "") or ""
        payload = _loads_json(text)
        return schema.model_validate(payload)

    def _responses_text(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.settings.extraction_model,
            input=[{"role": "user", "content": [{"type": "input_text", "text": prompt}]}],
        )
        text = getattr(response, "output_text", "") or ""
        if not text.strip():
            raise InvalidModelResponse("La respuesta del modelo esta vacia.")
        return text.strip() + "\n"


def _loads_json(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if not stripped:
        raise InvalidModelResponse("La respuesta del modelo esta vacia.")
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", stripped, flags=re.DOTALL)
        if not match:
            raise InvalidModelResponse("La respuesta del modelo no contiene JSON valido.")
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise InvalidModelResponse(f"JSON invalido en respuesta del modelo: {exc}") from exc


def _should_retry_openai_error(exc: BaseException) -> bool:
    return not isinstance(exc, BadRequestError)

