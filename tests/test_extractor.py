"""Tests for LLM extractor (mocked — no API calls)."""

import json
from unittest.mock import MagicMock, patch
import pytest

from structx.extractors.llm_extractor import LLMExtractor, ExtractionResult
from structx.schemas.registry import CONTACT_SCHEMA


@pytest.fixture
def mock_extractor():
    extractor = LLMExtractor(api_key="test")
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps({
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "555-1234",
        "company": "Acme Corp",
        "title": "Engineer",
    }))]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response
    extractor._client = mock_client
    return extractor


class TestLLMExtractor:
    @pytest.mark.asyncio
    async def test_extract_valid_data(self, mock_extractor):
        result = await mock_extractor.extract(
            "John Doe, Engineer at Acme Corp. john@example.com, 555-1234",
            CONTACT_SCHEMA,
        )
        assert isinstance(result, ExtractionResult)
        assert result.data["name"] == "John Doe"
        assert result.validation.valid is True
        assert result.retries == 0

    @pytest.mark.asyncio
    async def test_extract_with_retry(self):
        extractor = LLMExtractor(api_key="test")

        # First response: invalid (missing required 'name')
        bad_response = MagicMock()
        bad_response.content = [MagicMock(text='{"email": "test@test.com"}')]

        # Second response: valid
        good_response = MagicMock()
        good_response.content = [MagicMock(text=json.dumps({
            "name": "Jane",
            "email": "test@test.com",
        }))]

        mock_client = MagicMock()
        mock_client.messages.create.side_effect = [bad_response, good_response]
        extractor._client = mock_client

        result = await extractor.extract("Jane at test@test.com", CONTACT_SCHEMA, max_retries=1)
        assert result.data["name"] == "Jane"
        assert result.retries == 1

    def test_parse_json_direct(self):
        result = LLMExtractor._parse_json('{"key": "value"}')
        assert result == {"key": "value"}

    def test_parse_json_code_block(self):
        text = 'Here is the result:\n```json\n{"key": "value"}\n```'
        result = LLMExtractor._parse_json(text)
        assert result == {"key": "value"}

    def test_parse_json_embedded(self):
        text = 'The extracted data is {"key": "value"} as shown.'
        result = LLMExtractor._parse_json(text)
        assert result == {"key": "value"}

    def test_parse_json_invalid(self):
        result = LLMExtractor._parse_json("not json at all")
        assert result == {}
