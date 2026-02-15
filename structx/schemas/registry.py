"""Schema registry — define and manage extraction schemas."""

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FieldDefinition:
    """Definition of a single field to extract."""
    name: str
    type: str  # string, integer, number, boolean, array, object
    description: str
    required: bool = True
    enum: list[str] | None = None
    items_type: str | None = None  # for array fields


@dataclass
class ExtractionSchema:
    """A schema defining what structured data to extract from a document."""
    name: str
    description: str
    fields: list[FieldDefinition]
    version: str = "1.0"

    def to_json_schema(self) -> dict:
        """Convert to JSON Schema format for LLM instruction."""
        properties = {}
        required = []

        for f in self.fields:
            prop: dict[str, Any] = {"type": f.type, "description": f.description}
            if f.enum:
                prop["enum"] = f.enum
            if f.items_type and f.type == "array":
                prop["items"] = {"type": f.items_type}
            properties[f.name] = prop
            if f.required:
                required.append(f.name)

        return {
            "type": "object",
            "properties": properties,
            "required": required,
        }

    def to_prompt_instructions(self) -> str:
        """Generate human-readable extraction instructions for the LLM."""
        lines = [f"Extract the following fields into a JSON object:"]
        for f in self.fields:
            req = " (required)" if f.required else " (optional)"
            enum_note = f" — one of: {f.enum}" if f.enum else ""
            lines.append(f"  - {f.name} ({f.type}){req}: {f.description}{enum_note}")
        return "\n".join(lines)


# Built-in schemas for common extraction tasks
INVOICE_SCHEMA = ExtractionSchema(
    name="invoice",
    description="Extract structured data from invoices",
    fields=[
        FieldDefinition("vendor_name", "string", "Name of the vendor or company"),
        FieldDefinition("invoice_number", "string", "Invoice or reference number"),
        FieldDefinition("date", "string", "Invoice date in YYYY-MM-DD format"),
        FieldDefinition("total_amount", "number", "Total amount due"),
        FieldDefinition("currency", "string", "Currency code (e.g., USD, EUR)"),
        FieldDefinition("line_items", "array", "List of line item descriptions", items_type="string"),
    ],
)

CONTACT_SCHEMA = ExtractionSchema(
    name="contact",
    description="Extract contact information from text",
    fields=[
        FieldDefinition("name", "string", "Full name of the person"),
        FieldDefinition("email", "string", "Email address", required=False),
        FieldDefinition("phone", "string", "Phone number", required=False),
        FieldDefinition("company", "string", "Company or organization", required=False),
        FieldDefinition("title", "string", "Job title or role", required=False),
    ],
)

ARTICLE_SCHEMA = ExtractionSchema(
    name="article",
    description="Extract metadata from news articles or blog posts",
    fields=[
        FieldDefinition("title", "string", "Article title or headline"),
        FieldDefinition("author", "string", "Author name", required=False),
        FieldDefinition("date", "string", "Publication date in YYYY-MM-DD format", required=False),
        FieldDefinition("summary", "string", "Brief 1-2 sentence summary"),
        FieldDefinition("topics", "array", "Key topics or tags", items_type="string"),
        FieldDefinition("sentiment", "string", "Overall sentiment", enum=["positive", "negative", "neutral"]),
    ],
)

# Registry of built-in schemas
BUILTIN_SCHEMAS: dict[str, ExtractionSchema] = {
    "invoice": INVOICE_SCHEMA,
    "contact": CONTACT_SCHEMA,
    "article": ARTICLE_SCHEMA,
}
