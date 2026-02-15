"""Schema validation for extracted data."""

import json
from dataclasses import dataclass, field

from structx.schemas.registry import ExtractionSchema, FieldDefinition


@dataclass
class ValidationError:
    """A single validation error."""
    field: str
    message: str
    severity: str = "error"  # error, warning


@dataclass
class ValidationResult:
    """Result of validating extracted data against a schema."""
    valid: bool
    errors: list[ValidationError] = field(default_factory=list)
    warnings: list[ValidationError] = field(default_factory=list)
    confidence: float = 1.0  # overall confidence score

    @property
    def error_count(self) -> int:
        return len(self.errors)


TYPE_MAP = {
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "array": list,
    "object": dict,
}


def validate_extraction(data: dict, schema: ExtractionSchema) -> ValidationResult:
    """Validate extracted data against an ExtractionSchema.

    Checks required fields, types, and enum constraints.
    Returns a ValidationResult with errors and a confidence score.
    """
    errors = []
    warnings = []
    total_checks = 0
    passed_checks = 0

    for field_def in schema.fields:
        total_checks += 1

        # Check presence
        if field_def.name not in data:
            if field_def.required:
                errors.append(ValidationError(
                    field=field_def.name,
                    message=f"Required field '{field_def.name}' is missing",
                ))
            else:
                warnings.append(ValidationError(
                    field=field_def.name,
                    message=f"Optional field '{field_def.name}' is missing",
                    severity="warning",
                ))
                passed_checks += 1  # optional missing is OK
            continue

        value = data[field_def.name]

        # Check type
        expected_type = TYPE_MAP.get(field_def.type)
        if expected_type and not isinstance(value, expected_type):
            errors.append(ValidationError(
                field=field_def.name,
                message=f"Expected type '{field_def.type}', got '{type(value).__name__}'",
            ))
            continue

        # Check enum constraint
        if field_def.enum and value not in field_def.enum:
            errors.append(ValidationError(
                field=field_def.name,
                message=f"Value '{value}' not in allowed values: {field_def.enum}",
            ))
            continue

        # Check array items type
        if field_def.type == "array" and field_def.items_type and isinstance(value, list):
            items_expected = TYPE_MAP.get(field_def.items_type)
            if items_expected:
                for i, item in enumerate(value):
                    if not isinstance(item, items_expected):
                        warnings.append(ValidationError(
                            field=f"{field_def.name}[{i}]",
                            message=f"Array item type mismatch: expected '{field_def.items_type}'",
                            severity="warning",
                        ))

        passed_checks += 1

    # Check for extra fields not in schema
    schema_field_names = {f.name for f in schema.fields}
    for key in data:
        if key not in schema_field_names:
            warnings.append(ValidationError(
                field=key,
                message=f"Unexpected field '{key}' not in schema",
                severity="warning",
            ))

    confidence = passed_checks / total_checks if total_checks > 0 else 1.0

    return ValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        confidence=round(confidence, 4),
    )
