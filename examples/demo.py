"""Demo showing how to extract structured data from documents.

Requires ANTHROPIC_API_KEY in environment or .env file.
"""

import asyncio
import httpx

BASE_URL = "http://localhost:8002/api/v1"

SAMPLE_INVOICE = """
INVOICE #INV-2024-0042

From: CloudTech Solutions LLC
Date: January 15, 2024

Bill To: Acme Corporation

Items:
- Cloud hosting (January) — $2,500.00
- SSL Certificate renewal — $150.00
- Technical support (10 hours) — $1,500.00

Subtotal: $4,150.00
Tax (8%): $332.00
Total Due: $4,482.00

Payment due within 30 days. Currency: USD.
"""

SAMPLE_ARTICLE = """
OpenAI Launches GPT-5 with Breakthrough Reasoning Capabilities

By Sarah Chen | March 15, 2025

OpenAI today unveiled GPT-5, its most advanced language model to date,
featuring significant improvements in mathematical reasoning and code
generation. The model demonstrates a 40% improvement on graduate-level
science benchmarks compared to its predecessor.

Industry analysts are calling this a major leap forward in AI capabilities,
though concerns about safety and deployment speed remain.
"""


async def main():
    async with httpx.AsyncClient() as client:
        # 1. List available schemas
        resp = await client.get(f"{BASE_URL}/schemas")
        print("Available schemas:")
        for schema in resp.json():
            print(f"  - {schema['name']}: {schema['description']}")

        # 2. Extract invoice data
        print("\n--- Invoice Extraction ---")
        resp = await client.post(f"{BASE_URL}/extract", json={
            "content": SAMPLE_INVOICE,
            "schema_name": "invoice",
        })
        result = resp.json()
        print(f"Valid: {result['valid']} | Confidence: {result['confidence']}")
        print(f"Data: {result['data']}")

        # 3. Extract article metadata
        print("\n--- Article Extraction ---")
        resp = await client.post(f"{BASE_URL}/extract", json={
            "content": SAMPLE_ARTICLE,
            "schema_name": "article",
        })
        result = resp.json()
        print(f"Valid: {result['valid']} | Confidence: {result['confidence']}")
        print(f"Data: {result['data']}")

        # 4. Custom schema extraction
        print("\n--- Custom Schema ---")
        resp = await client.post(f"{BASE_URL}/extract", json={
            "content": "The meeting is scheduled for March 20 at 2pm in Room 401. Attendees: Bob, Carol, Dave.",
            "custom_schema": [
                {"name": "date", "type": "string", "description": "Meeting date"},
                {"name": "time", "type": "string", "description": "Meeting time"},
                {"name": "location", "type": "string", "description": "Room or location"},
                {"name": "attendees", "type": "array", "description": "List of attendee names"},
            ],
            "schema_description": "Meeting details extraction",
        })
        result = resp.json()
        print(f"Data: {result['data']}")


if __name__ == "__main__":
    asyncio.run(main())
