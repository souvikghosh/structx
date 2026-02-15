"""LLM-powered structured data extraction with retry logic."""

import json
from dataclasses import dataclass

import anthropic

from structx.config import settings
from structx.schemas.registry import ExtractionSchema
from structx.schemas.validator import validate_extraction, ValidationResult

EXTRACTION_PROMPT = """Extract structured data from the following document according to the schema below.

## Schema
{schema_instructions}

## JSON Schema
{json_schema}

## Document
{document}

## Instructions
- Return ONLY a valid JSON object matching the schema above.
- If a field cannot be determined from the document, use null for optional fields.
- For required fields, make your best extraction from the available text.
- Do not include any explanation, only the JSON object."""

RETRY_PROMPT = """The previous extraction had validation errors. Please fix them.

## Errors
{errors}

## Previous Output
{previous_output}

## Original Document
{document}

## Schema
{schema_instructions}

Return ONLY the corrected JSON object."""


@dataclass
class ExtractionResult:
    """Result from a structured data extraction."""
    data: dict
    validation: ValidationResult
    raw_response: str
    retries: int = 0
    model: str = ""


class LLMExtractor:
    """Extract structured data from text using Claude with schema-guided prompting."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.anthropic_api_key
        self.model = model or settings.extraction_model
        self._client: anthropic.Anthropic | None = None

    @property
    def client(self) -> anthropic.Anthropic:
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=self.api_key)
        return self._client

    async def extract(
        self,
        document: str,
        schema: ExtractionSchema,
        max_retries: int | None = None,
    ) -> ExtractionResult:
        """Extract structured data from a document using the given schema.

        Includes automatic retry with error feedback if validation fails.
        """
        max_retries = max_retries if max_retries is not None else settings.max_retries

        # Initial extraction
        prompt = EXTRACTION_PROMPT.format(
            schema_instructions=schema.to_prompt_instructions(),
            json_schema=json.dumps(schema.to_json_schema(), indent=2),
            document=document,
        )

        raw_response = self._call_llm(prompt)
        data = self._parse_json(raw_response)
        validation = validate_extraction(data, schema)

        retries = 0

        # Retry loop with error feedback
        while not validation.valid and retries < max_retries:
            retries += 1
            error_descriptions = "\n".join(
                f"- {e.field}: {e.message}" for e in validation.errors
            )
            retry_prompt = RETRY_PROMPT.format(
                errors=error_descriptions,
                previous_output=json.dumps(data, indent=2),
                document=document,
                schema_instructions=schema.to_prompt_instructions(),
            )

            raw_response = self._call_llm(retry_prompt)
            data = self._parse_json(raw_response)
            validation = validate_extraction(data, schema)

        return ExtractionResult(
            data=data,
            validation=validation,
            raw_response=raw_response,
            retries=retries,
            model=self.model,
        )

    def _call_llm(self, prompt: str) -> str:
        """Call Claude and return the text response."""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text.strip()

    @staticmethod
    def _parse_json(text: str) -> dict:
        """Parse JSON from LLM response, handling markdown code blocks."""
        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # Try extracting from code block
        if "```" in text:
            blocks = text.split("```")
            for block in blocks[1::2]:  # odd-indexed blocks are inside fences
                block = block.strip()
                if block.startswith("json"):
                    block = block[4:].strip()
                try:
                    return json.loads(block)
                except json.JSONDecodeError:
                    continue

        # Last resort: try to find JSON object in text
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                pass

        return {}
