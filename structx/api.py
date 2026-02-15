"""FastAPI application with extraction endpoints."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from structx import __version__
from structx.schemas.registry import (
    ExtractionSchema, FieldDefinition, BUILTIN_SCHEMAS,
)
from structx.schemas.validator import validate_extraction
from structx.extractors.llm_extractor import LLMExtractor
from structx.extractors.parsers import parse_document

app = FastAPI(
    title="structx",
    description="AI-powered structured data extraction from unstructured documents",
    version=__version__,
)

_extractor = LLMExtractor()


# --- Request/Response Models ---

class FieldDef(BaseModel):
    name: str
    type: str = "string"
    description: str
    required: bool = True
    enum: list[str] | None = None

class ExtractRequest(BaseModel):
    content: str = Field(..., description="Document content to extract from")
    content_type: str = Field(default="text", description="Content type: text, html, markdown")
    schema_name: str | None = Field(default=None, description="Built-in schema name")
    custom_schema: list[FieldDef] | None = Field(default=None, description="Custom field definitions")
    schema_description: str = Field(default="Custom extraction", description="Schema description")
    max_retries: int = Field(default=3, ge=0, le=5)

class ExtractResponse(BaseModel):
    data: dict
    valid: bool
    confidence: float
    retries: int
    errors: list[str]
    warnings: list[str]

class SchemaInfo(BaseModel):
    name: str
    description: str
    fields: list[dict]

class HealthResponse(BaseModel):
    status: str
    version: str
    schemas: list[str]


# --- Endpoints ---

@app.get("/api/v1/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="healthy",
        version=__version__,
        schemas=list(BUILTIN_SCHEMAS.keys()),
    )


@app.get("/api/v1/schemas", response_model=list[SchemaInfo])
async def list_schemas():
    """List all built-in extraction schemas."""
    return [
        SchemaInfo(
            name=s.name,
            description=s.description,
            fields=[
                {"name": f.name, "type": f.type, "description": f.description, "required": f.required}
                for f in s.fields
            ],
        )
        for s in BUILTIN_SCHEMAS.values()
    ]


@app.post("/api/v1/extract", response_model=ExtractResponse)
async def extract(request: ExtractRequest):
    """Extract structured data from a document.

    Either specify a built-in schema_name or provide custom_schema fields.
    """
    # Resolve schema
    if request.schema_name:
        schema = BUILTIN_SCHEMAS.get(request.schema_name)
        if not schema:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown schema: {request.schema_name}. Available: {list(BUILTIN_SCHEMAS.keys())}",
            )
    elif request.custom_schema:
        schema = ExtractionSchema(
            name="custom",
            description=request.schema_description,
            fields=[
                FieldDefinition(
                    name=f.name, type=f.type, description=f.description,
                    required=f.required, enum=f.enum,
                )
                for f in request.custom_schema
            ],
        )
    else:
        raise HTTPException(status_code=400, detail="Provide either schema_name or custom_schema")

    # Parse document
    text = parse_document(request.content, request.content_type)
    if not text.strip():
        raise HTTPException(status_code=400, detail="Document is empty after parsing")

    # Extract
    result = await _extractor.extract(text, schema, max_retries=request.max_retries)

    return ExtractResponse(
        data=result.data,
        valid=result.validation.valid,
        confidence=result.validation.confidence,
        retries=result.retries,
        errors=[f"{e.field}: {e.message}" for e in result.validation.errors],
        warnings=[f"{w.field}: {w.message}" for w in result.validation.warnings],
    )


@app.post("/api/v1/validate")
async def validate(data: dict, schema_name: str):
    """Validate already-extracted data against a built-in schema."""
    schema = BUILTIN_SCHEMAS.get(schema_name)
    if not schema:
        raise HTTPException(status_code=400, detail=f"Unknown schema: {schema_name}")

    result = validate_extraction(data, schema)
    return {
        "valid": result.valid,
        "confidence": result.confidence,
        "errors": [{"field": e.field, "message": e.message} for e in result.errors],
        "warnings": [{"field": w.field, "message": w.message} for w in result.warnings],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("structx.api:app", host="0.0.0.0", port=8002, reload=True)
