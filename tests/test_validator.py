"""Tests for schema validation (deterministic — no LLM calls)."""

import pytest
from structx.schemas.registry import ExtractionSchema, FieldDefinition, INVOICE_SCHEMA
from structx.schemas.validator import validate_extraction


@pytest.fixture
def simple_schema():
    return ExtractionSchema(
        name="test",
        description="Test schema",
        fields=[
            FieldDefinition("name", "string", "Person name"),
            FieldDefinition("age", "integer", "Age in years"),
            FieldDefinition("email", "string", "Email", required=False),
        ],
    )


class TestValidateExtraction:
    def test_valid_data(self, simple_schema):
        data = {"name": "Alice", "age": 30}
        result = validate_extraction(data, simple_schema)
        assert result.valid is True
        assert result.error_count == 0

    def test_missing_required_field(self, simple_schema):
        data = {"age": 30}  # missing 'name'
        result = validate_extraction(data, simple_schema)
        assert result.valid is False
        assert any("name" in e.field for e in result.errors)

    def test_missing_optional_field(self, simple_schema):
        data = {"name": "Alice", "age": 30}  # missing optional 'email'
        result = validate_extraction(data, simple_schema)
        assert result.valid is True
        assert any("email" in w.field for w in result.warnings)

    def test_type_mismatch(self, simple_schema):
        data = {"name": "Alice", "age": "thirty"}  # age should be int
        result = validate_extraction(data, simple_schema)
        assert result.valid is False
        assert any("age" in e.field for e in result.errors)

    def test_enum_constraint(self):
        schema = ExtractionSchema(
            name="test",
            description="test",
            fields=[
                FieldDefinition("status", "string", "Status", enum=["active", "inactive"]),
            ],
        )
        valid = validate_extraction({"status": "active"}, schema)
        assert valid.valid is True

        invalid = validate_extraction({"status": "unknown"}, schema)
        assert invalid.valid is False

    def test_extra_fields_warning(self, simple_schema):
        data = {"name": "Alice", "age": 30, "extra_field": "surprise"}
        result = validate_extraction(data, simple_schema)
        assert result.valid is True  # extra fields don't cause failure
        assert any("extra_field" in w.field for w in result.warnings)

    def test_confidence_score(self, simple_schema):
        full = validate_extraction({"name": "Alice", "age": 30}, simple_schema)
        assert full.confidence == 1.0

        partial = validate_extraction({"age": 30}, simple_schema)
        assert partial.confidence < 1.0

    def test_invoice_schema_valid(self):
        data = {
            "vendor_name": "Acme Corp",
            "invoice_number": "INV-001",
            "date": "2024-01-15",
            "total_amount": 1500.00,
            "currency": "USD",
            "line_items": ["Widget A", "Widget B"],
        }
        result = validate_extraction(data, INVOICE_SCHEMA)
        assert result.valid is True


class TestExtractionSchema:
    def test_to_json_schema(self, simple_schema):
        js = simple_schema.to_json_schema()
        assert js["type"] == "object"
        assert "name" in js["properties"]
        assert "name" in js["required"]
        assert "email" not in js["required"]

    def test_to_prompt_instructions(self, simple_schema):
        instructions = simple_schema.to_prompt_instructions()
        assert "name" in instructions
        assert "(required)" in instructions
        assert "(optional)" in instructions
