"""Batch extraction — process multiple documents."""

from dataclasses import dataclass, field

from structx.schemas.registry import ExtractionSchema
from structx.extractors.llm_extractor import LLMExtractor, ExtractionResult


@dataclass
class BatchResult:
    """Result from batch extraction across multiple documents."""
    total: int = 0
    succeeded: int = 0
    failed: int = 0
    results: list[dict] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        return self.succeeded / self.total if self.total > 0 else 0.0


class BatchExtractor:
    """Extract structured data from multiple documents."""

    def __init__(self, extractor: LLMExtractor | None = None):
        self.extractor = extractor or LLMExtractor()

    async def extract_batch(
        self,
        documents: list[dict],
        schema: ExtractionSchema,
    ) -> BatchResult:
        """Extract data from multiple documents.

        Args:
            documents: List of dicts with 'content' and optional 'id' keys
            schema: The extraction schema to apply
        """
        batch_result = BatchResult(total=len(documents))

        for doc in documents:
            doc_id = doc.get("id", f"doc_{documents.index(doc)}")
            content = doc["content"]

            try:
                result = await self.extractor.extract(content, schema)
                batch_result.results.append({
                    "id": doc_id,
                    "data": result.data,
                    "valid": result.validation.valid,
                    "confidence": result.validation.confidence,
                    "retries": result.retries,
                })
                if result.validation.valid:
                    batch_result.succeeded += 1
                else:
                    batch_result.failed += 1
            except Exception as e:
                batch_result.failed += 1
                batch_result.results.append({
                    "id": doc_id,
                    "data": {},
                    "valid": False,
                    "error": str(e),
                })

        return batch_result
