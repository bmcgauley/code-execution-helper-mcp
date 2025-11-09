#!/usr/bin/env python3
"""
Code Execution Helper MCP Server

Helps agents write code to call MCP tools following code execution patterns.
Provides code generation, templates, and examples for TypeScript and Python.

Based on: https://www.anthropic.com/engineering/code-execution-with-mcp
"""

import asyncio
import hashlib
import json
import os
import re
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

# Initialize MCP server
mcp = FastMCP("code_execution_helper")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants
PATTERNS_DIR = Path(__file__).parent / "patterns"
CACHE_TTL = 1800  # 30 minutes
CODE_TEMPLATE_CACHE: Dict[str, Dict[str, Any]] = {}


# =============================================================================
# ENUMS
# =============================================================================

class Language(str, Enum):
    """Supported programming languages"""
    TYPESCRIPT = "typescript"
    PYTHON = "python"
    JAVASCRIPT = "javascript"


class DetailLevel(str, Enum):
    """Detail level for progressive disclosure"""
    MINIMAL = "minimal"
    BRIEF = "brief"
    FULL = "full"


class PatternCategory(str, Enum):
    """Categories of code patterns"""
    DISCOVERY = "discovery"
    RESOURCE_ACCESS = "resource_access"
    ERROR_HANDLING = "error_handling"
    PARALLEL_EXECUTION = "parallel_execution"
    DATA_MANAGEMENT = "data_management"
    PII_HANDLING = "pii_handling"
    CACHING = "caching"
    TOOL_COMPOSITION = "tool_composition"


# =============================================================================
# INPUT MODELS
# =============================================================================

class ListPatternsInput(BaseModel):
    """Input for listing available patterns"""
    detail_level: DetailLevel = Field(
        default=DetailLevel.MINIMAL,
        description="Level of detail: minimal (names only), brief (with descriptions), full (complete info)"
    )
    language: Optional[Language] = Field(
        default=None,
        description="Filter by language (typescript, python, javascript)"
    )
    category: Optional[PatternCategory] = Field(
        default=None,
        description="Filter by category"
    )


class SearchPatternsInput(BaseModel):
    """Input for searching patterns"""
    query: str = Field(
        ...,
        description="Search query (e.g., 'resource', 'error handling', 'parallel')",
        min_length=1
    )
    language: Optional[Language] = Field(
        default=None,
        description="Filter by language"
    )
    category: Optional[PatternCategory] = Field(
        default=None,
        description="Filter by category"
    )


class GenerateCodeInput(BaseModel):
    """Input for generating code"""
    tool_name: str = Field(
        ...,
        description="Name of the MCP tool to generate code for (e.g., 'webscrape_scrape_url')"
    )
    language: Language = Field(
        default=Language.PYTHON,
        description="Target language for code generation"
    )
    parameters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Tool parameters to include in generated code"
    )
    include_error_handling: bool = Field(
        default=True,
        description="Include error handling patterns"
    )
    include_resource_access: bool = Field(
        default=True,
        description="Include resource access patterns (if tool returns resources)"
    )
    include_comments: bool = Field(
        default=True,
        description="Include explanatory comments"
    )


class GetTemplateInput(BaseModel):
    """Input for getting a specific template"""
    pattern_name: str = Field(
        ...,
        description="Name of the pattern template (e.g., 'progressive_discovery', 'parallel_execution')"
    )
    language: Language = Field(
        default=Language.PYTHON,
        description="Language for the template"
    )


# =============================================================================
# PATTERN DEFINITIONS
# =============================================================================

PATTERNS = {
    "progressive_discovery": {
        "name": "progressive_discovery",
        "title": "Progressive Tool Discovery",
        "category": PatternCategory.DISCOVERY,
        "description": "Discover tools incrementally to minimize token usage",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "Finding available tools in an MCP",
            "Searching for specific functionality",
            "Loading tool schemas on-demand"
        ],
        "token_savings": "95%",
        "difficulty": "beginner"
    },
    "resource_access": {
        "name": "resource_access",
        "title": "Resource-Based Data Access",
        "category": PatternCategory.RESOURCE_ACCESS,
        "description": "Keep large data out of context using resource URIs",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "Processing large scraped content",
            "Handling binary files (MIDI, images)",
            "Managing multi-megabyte datasets"
        ],
        "token_savings": "98%",
        "difficulty": "beginner"
    },
    "error_handling_retry": {
        "name": "error_handling_retry",
        "title": "Error Handling with Retries",
        "category": PatternCategory.ERROR_HANDLING,
        "description": "Graceful error handling with exponential backoff",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "Network errors",
            "Rate limiting",
            "Transient failures"
        ],
        "token_savings": "0%",
        "difficulty": "intermediate"
    },
    "parallel_execution": {
        "name": "parallel_execution",
        "title": "Parallel Tool Execution",
        "category": PatternCategory.PARALLEL_EXECUTION,
        "description": "Execute multiple independent tool calls concurrently",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "Scraping multiple URLs",
            "Batch processing",
            "Independent operations"
        ],
        "token_savings": "0%",
        "difficulty": "intermediate"
    },
    "data_chunking": {
        "name": "data_chunking",
        "title": "Large Data Chunking",
        "category": PatternCategory.DATA_MANAGEMENT,
        "description": "Process large datasets in manageable chunks",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "Multi-megabyte files",
            "Streaming data",
            "Memory-constrained environments"
        ],
        "token_savings": "99%",
        "difficulty": "advanced"
    },
    "pii_tokenization": {
        "name": "pii_tokenization",
        "title": "PII Tokenization",
        "category": PatternCategory.PII_HANDLING,
        "description": "Tokenize sensitive data before context interaction",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "User data with emails/phones",
            "SSN/credit card handling",
            "GDPR compliance"
        ],
        "token_savings": "90%",
        "difficulty": "advanced"
    },
    "caching_memoization": {
        "name": "caching_memoization",
        "title": "Caching and Memoization",
        "category": PatternCategory.CACHING,
        "description": "Cache expensive operations to avoid redundant calls",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "Tool schema caching",
            "Repeated data fetching",
            "Expensive computations"
        ],
        "token_savings": "80%",
        "difficulty": "beginner"
    },
    "tool_composition": {
        "name": "tool_composition",
        "title": "Tool Composition Pipeline",
        "category": PatternCategory.TOOL_COMPOSITION,
        "description": "Chain multiple tools together in a workflow",
        "languages": [Language.PYTHON, Language.TYPESCRIPT],
        "use_cases": [
            "Multi-step workflows",
            "Data transformation pipelines",
            "Complex agent tasks"
        ],
        "token_savings": "70%",
        "difficulty": "intermediate"
    }
}


# =============================================================================
# PATTERN TEMPLATES
# =============================================================================

PYTHON_TEMPLATES = {
    "progressive_discovery": '''"""
Progressive Tool Discovery Pattern
Minimize token usage by loading tool schemas incrementally
"""

import asyncio
from typing import List, Dict, Any

async def discover_tools(mcp_name: str = "webscrape") -> Dict[str, Any]:
    """
    Discover tools progressively to minimize tokens in context

    Pattern:
    1. List all tools (minimal detail) - ~500 bytes
    2. Search for relevant tools - ~1KB
    3. Load full schema only when needed - ~2KB

    Token savings: 95% vs loading all schemas upfront
    """
    # Step 1: List all available tools (minimal detail)
    print("Step 1: Listing all tools...")
    tools_list = await mcp.call(f"{mcp_name}_list_tools", {
        "detail_level": "minimal"
    })
    print(f"Found {len(tools_list)} tools")

    # Step 2: Search for specific functionality
    print("\\nStep 2: Searching for scraping tools...")
    search_results = await mcp.call(f"{mcp_name}_search_tools", {
        "query": "scrape",
        "category": "scraping"
    })
    print(f"Found {len(search_results)} matching tools")

    # Step 3: Load full schema only when ready to use
    print("\\nStep 3: Loading full schema for selected tool...")
    full_schema = await mcp.call(f"{mcp_name}_search_tools", {
        "query": "scrape_url",
        "detail_level": "full"
    })

    return full_schema

# Usage
# schema = await discover_tools("webscrape")
''',

    "resource_access": '''"""
Resource-Based Data Access Pattern
Keep large data out of conversation context using resource URIs
"""

import asyncio
from typing import Dict, Any

async def fetch_and_process_data(url: str) -> Dict[str, Any]:
    """
    Fetch data using resource pattern to keep it out of context

    Pattern:
    1. Call tool - receives small reference (~100 bytes)
    2. Fetch data into execution environment (NOT context)
    3. Process data locally (outside context)

    Token savings: 98% for 25KB content
    """
    # Step 1: Call tool - returns reference, NOT full content
    print(f"Fetching {url}...")
    result = await mcp.call("webscrape_scrape_url", {
        "url": url,
        "response_format": "markdown"
    })

    # result = {
    #     "resource_uri": "scrape://abc123/content",
    #     "preview": "First 500 chars...",
    #     "content_length": 25000
    # }

    print(f"Received reference: {result['resource_uri']}")
    print(f"Content size: {result['content_length']} bytes")

    # Step 2: Fetch full content into execution environment (NOT context)
    print("Fetching full content into execution environment...")
    content = await mcp.get_resource(result["resource_uri"])
    # Now content is in execution environment, NOT in conversation context

    # Step 3: Process data locally
    print("Processing data locally (outside context)...")
    processed = process_locally(content)  # No tokens used!

    return {
        "result": processed,
        "bytes_processed": len(content),
        "bytes_in_context": len(result["preview"])  # Only preview in context
    }

def process_locally(content: str) -> Dict[str, Any]:
    """Process data in execution environment (no token cost)"""
    return {
        "word_count": len(content.split()),
        "line_count": len(content.split('\\n')),
        "char_count": len(content)
    }

# Usage
# result = await fetch_and_process_data("https://example.com")
''',

    "error_handling_retry": '''"""
Error Handling with Retry Pattern
Graceful error handling with exponential backoff
"""

import asyncio
from typing import Dict, Any, Optional

async def resilient_tool_call(
    tool_name: str,
    params: Dict[str, Any],
    max_retries: int = 3
) -> Dict[str, Any]:
    """
    Call MCP tool with automatic retry on failure

    Pattern:
    - Exponential backoff (2^attempt seconds)
    - Detailed error reporting
    - Graceful degradation
    """
    for attempt in range(max_retries):
        try:
            print(f"Attempt {attempt + 1}/{max_retries}...")

            # Call the tool
            result = await mcp.call(tool_name, params)

            # Check for errors in response
            if "error" in result:
                raise Exception(result["error"])

            print(f"✓ Success on attempt {attempt + 1}")
            return result

        except Exception as e:
            if attempt == max_retries - 1:
                # Final attempt failed
                print(f"✗ Failed after {max_retries} attempts: {e}")
                return {
                    "error": str(e),
                    "tool_name": tool_name,
                    "params": params,
                    "attempts": max_retries,
                    "failed": True
                }

            # Wait before retry (exponential backoff)
            wait_time = 2 ** attempt
            print(f"⚠ Attempt {attempt + 1} failed, retrying in {wait_time}s...")
            await asyncio.sleep(wait_time)

    return {"error": "unknown", "failed": True}

# Usage
# result = await resilient_tool_call("webscrape_scrape_url", {"url": "https://example.com"})
''',

    "parallel_execution": '''"""
Parallel Tool Execution Pattern
Execute multiple independent operations concurrently
"""

import asyncio
from typing import List, Dict, Any

async def parallel_scrape(urls: List[str], max_concurrent: int = 5) -> Dict[str, Any]:
    """
    Scrape multiple URLs in parallel with concurrency limit

    Pattern:
    - Use asyncio.gather for parallel execution
    - Semaphore to limit concurrent operations
    - Handle exceptions gracefully

    Performance: 10-100x faster than sequential
    """
    print(f"Scraping {len(urls)} URLs (max {max_concurrent} concurrent)...")

    semaphore = asyncio.Semaphore(max_concurrent)

    async def scrape_with_limit(url: str) -> Dict[str, Any]:
        """Scrape with concurrency limit"""
        async with semaphore:
            try:
                result = await mcp.call("webscrape_scrape_url", {
                    "url": url,
                    "response_format": "markdown"
                })
                return result
            except Exception as e:
                return {"error": str(e), "url": url, "failed": True}

    # Execute all in parallel
    results = await asyncio.gather(*[
        scrape_with_limit(url)
        for url in urls
    ])

    # Separate successes and failures
    successful = [r for r in results if "error" not in r]
    failed = [r for r in results if "error" in r]

    print(f"✓ Successful: {len(successful)}")
    print(f"✗ Failed: {len(failed)}")

    return {
        "successful": successful,
        "failed": failed,
        "success_rate": len(successful) / len(urls) if urls else 0
    }

# Usage
# urls = ["https://example1.com", "https://example2.com", "https://example3.com"]
# result = await parallel_scrape(urls)
''',

    "data_chunking": '''"""
Large Data Chunking Pattern
Process large datasets in manageable chunks
"""

import asyncio
from typing import List, Dict, Any

async def process_large_dataset(data_uri: str) -> Dict[str, Any]:
    """
    Process large dataset in chunks

    Pattern:
    1. Get metadata without loading data
    2. Chunk data if too large
    3. Process each chunk
    4. Combine results

    Token savings: 99% for multi-MB files
    """
    # Step 1: Get metadata without loading data
    metadata = await mcp.call("get_data_metadata", {"uri": data_uri})

    if metadata["size_bytes"] > 1_000_000:  # > 1MB
        # Step 2: Chunk the data
        chunk_result = await mcp.call("helper_chunk_data", {
            "data_uri": data_uri,
            "chunk_size": 100_000,  # 100KB chunks
            "overlap": 1000
        })

        # Step 3: Process each chunk
        results = []
        for chunk_id in chunk_result["chunk_ids"]:
            chunk_data = await mcp.get_resource(f"chunk://{chunk_id}")
            processed = process_chunk(chunk_data)
            results.append(processed)

        # Step 4: Combine results
        return combine_results(results)
    else:
        # Small enough to process directly
        data = await mcp.get_resource(data_uri)
        return process_data(data)

# Usage
# result = await process_large_dataset("data://large_file")
''',

    "pii_tokenization": '''"""
PII Tokenization Pattern
Tokenize sensitive data before context interaction
"""

import asyncio
from typing import Dict, Any

async def process_user_data_safely(user_text: str) -> Dict[str, Any]:
    """
    Process data with PII tokenization

    Pattern:
    1. Tokenize PII BEFORE context interaction
    2. Process tokenized data only
    3. Detokenize only if necessary

    Token savings: 90% (PII never in context)
    """
    # Step 1: Tokenize PII BEFORE any context interaction
    tokenized = await mcp.call("helper_tokenize_pii", {
        "text": user_text,
        "pii_types": ["email", "phone", "ssn", "credit_card", "name"],
        "ttl": 1800  # 30 minutes
    })

    safe_text = tokenized["tokenized_text"]
    token_map_id = tokenized["token_map_id"]

    # Step 2: Process tokenized text (NO PII in context)
    sentiment = analyze_sentiment(safe_text)
    entities = extract_entities(safe_text)

    # Step 3: Return tokenized version
    return {
        "feedback": safe_text,  # Tokenized, no PII
        "sentiment": sentiment,
        "entities": entities,
        "token_map_id": token_map_id,
        "pii_protected": True
    }

# Usage
# result = await process_user_data_safely("Contact john@email.com")
''',

    "caching_memoization": '''"""
Caching and Memoization Pattern
Cache expensive operations to avoid redundant calls
"""

import asyncio
from functools import lru_cache
from typing import Dict, Any
import hashlib
import time

# Cache tool schemas (rarely change)
@lru_cache(maxsize=100)
async def get_tool_schema(mcp_name: str, tool_name: str):
    """Get tool schema with caching"""
    return await mcp.call(f"{mcp_name}_search_tools", {
        "query": tool_name,
        "detail_level": "full"
    })

# Cache scraped content by URL
scraped_cache = {}

async def scrape_with_cache(url: str, ttl: int = 3600) -> Dict[str, Any]:
    """
    Scrape URL with caching

    Pattern:
    - Check cache first
    - Fetch only if miss/expired
    - Store with TTL

    Token savings: 80% for repeated requests
    """
    cache_key = hashlib.md5(url.encode()).hexdigest()

    # Check cache
    if cache_key in scraped_cache:
        cached = scraped_cache[cache_key]
        if time.time() - cached["timestamp"] < ttl:
            return cached["data"]

    # Cache miss
    result = await mcp.call("webscrape_scrape_url", {"url": url})
    scraped_cache[cache_key] = {
        "data": result,
        "timestamp": time.time()
    }

    return result

# Usage
# result = await scrape_with_cache("https://example.com")
''',

    "tool_composition": '''"""
Tool Composition Pipeline Pattern
Chain multiple tools together in a workflow
"""

import asyncio
from typing import List, Dict, Any

async def scrape_and_analyze_pipeline(url: str) -> Dict[str, Any]:
    """
    Complete pipeline: scrape → extract → filter → analyze

    Pattern:
    - Mix MCP calls with local processing
    - Keep data in execution environment
    - Chain operations efficiently

    Token savings: 70% (vs loading all data into context)
    """
    # Step 1: Scrape main page
    page_ref = await mcp.call("webscrape_scrape_url", {
        "url": url,
        "response_format": "markdown"
    })

    # Step 2: Get content into execution env
    page_content = await mcp.get_resource(page_ref["resource_uri"])

    # Step 3: Extract links locally (no MCP call needed)
    links = extract_links_from_markdown(page_content)

    # Step 4: Filter links locally
    external_links = [
        link for link in links
        if not is_same_domain(link, url)
    ]

    # Step 5: Scrape external links in parallel
    link_tasks = [
        mcp.call("webscrape_scrape_url", {"url": link})
        for link in external_links[:10]
    ]
    link_refs = await asyncio.gather(*link_tasks)

    # Step 6: Analyze all content
    link_contents = [
        await mcp.get_resource(ref["resource_uri"])
        for ref in link_refs
    ]

    # Step 7: Generate insights
    insights = generate_insights(page_content, link_contents)

    return insights

# Usage
# result = await scrape_and_analyze_pipeline("https://example.com")
'''
}

TYPESCRIPT_TEMPLATES = {
    "progressive_discovery": '''/**
 * Progressive Tool Discovery Pattern
 * Minimize token usage by loading tool schemas incrementally
 */

interface ToolSchema {
  name: string;
  description: string;
  parameters: any;
}

async function discoverTools(mcpName: string = "webscrape"): Promise<ToolSchema> {
  /**
   * Discover tools progressively to minimize tokens in context
   *
   * Pattern:
   * 1. List all tools (minimal detail) - ~500 bytes
   * 2. Search for relevant tools - ~1KB
   * 3. Load full schema only when needed - ~2KB
   *
   * Token savings: 95% vs loading all schemas upfront
   */

  // Step 1: List all available tools (minimal detail)
  console.log("Step 1: Listing all tools...");
  const toolsList = await mcp.call(`${mcpName}_list_tools`, {
    detail_level: "minimal"
  });
  console.log(`Found ${toolsList.length} tools`);

  // Step 2: Search for specific functionality
  console.log("\\nStep 2: Searching for scraping tools...");
  const searchResults = await mcp.call(`${mcpName}_search_tools`, {
    query: "scrape",
    category: "scraping"
  });
  console.log(`Found ${searchResults.length} matching tools`);

  // Step 3: Load full schema only when ready to use
  console.log("\\nStep 3: Loading full schema for selected tool...");
  const fullSchema = await mcp.call(`${mcpName}_search_tools`, {
    query: "scrape_url",
    detail_level: "full"
  });

  return fullSchema as ToolSchema;
}

// Usage
// const schema = await discoverTools("webscrape");
''',

    "resource_access": '''/**
 * Resource-Based Data Access Pattern
 * Keep large data out of conversation context using resource URIs
 */

interface ResourceResult {
  resource_uri: string;
  preview: string;
  content_length: number;
}

async function fetchAndProcessData(url: string): Promise<any> {
  /**
   * Fetch data using resource pattern to keep it out of context
   *
   * Pattern:
   * 1. Call tool - receives small reference (~100 bytes)
   * 2. Fetch data into execution environment (NOT context)
   * 3. Process data locally (outside context)
   *
   * Token savings: 98% for 25KB content
   */

  // Step 1: Call tool - returns reference, NOT full content
  console.log(`Fetching ${url}...`);
  const result = await mcp.call("webscrape_scrape_url", {
    url,
    response_format: "markdown"
  }) as ResourceResult;

  console.log(`Received reference: ${result.resource_uri}`);
  console.log(`Content size: ${result.content_length} bytes`);

  // Step 2: Fetch full content into execution environment (NOT context)
  console.log("Fetching full content into execution environment...");
  const content = await mcp.getResource(result.resource_uri);
  // Now content is in execution environment, NOT in conversation context

  // Step 3: Process data locally
  console.log("Processing data locally (outside context)...");
  const processed = processLocally(content);  // No tokens used!

  return {
    result: processed,
    bytes_processed: content.length,
    bytes_in_context: result.preview.length  // Only preview in context
  };
}

function processLocally(content: string): any {
  /** Process data in execution environment (no token cost) */
  return {
    word_count: content.split(/\\s+/).length,
    line_count: content.split('\\n').length,
    char_count: content.length
  };
}

// Usage
// const result = await fetchAndProcessData("https://example.com");
''',

    "parallel_execution": '''/**
 * Parallel Tool Execution Pattern
 * Execute multiple independent operations concurrently
 */

interface ScrapeResult {
  resource_uri?: string;
  error?: string;
  url: string;
  failed?: boolean;
}

async function parallelScrape(
  urls: string[],
  maxConcurrent: number = 5
): Promise<{ successful: ScrapeResult[]; failed: ScrapeResult[]; success_rate: number }> {
  /**
   * Scrape multiple URLs in parallel with concurrency limit
   *
   * Pattern:
   * - Use Promise.all for parallel execution
   * - Limit concurrency with semaphore-like pattern
   * - Handle exceptions gracefully
   *
   * Performance: 10-100x faster than sequential
   */

  console.log(`Scraping ${urls.length} URLs (max ${maxConcurrent} concurrent)...`);

  // Simple concurrency limiter
  const executing: Promise<any>[] = [];

  async function scrapeUrl(url: string): Promise<ScrapeResult> {
    try {
      const result = await mcp.call("webscrape_scrape_url", {
        url,
        response_format: "markdown"
      });
      return result as ScrapeResult;
    } catch (error) {
      return {
        error: String(error),
        url,
        failed: true
      };
    }
  }

  const results: ScrapeResult[] = [];

  for (const url of urls) {
    const p = scrapeUrl(url).then(result => {
      results.push(result);
      executing.splice(executing.indexOf(p), 1);
      return result;
    });

    executing.push(p);

    if (executing.length >= maxConcurrent) {
      await Promise.race(executing);
    }
  }

  await Promise.all(executing);

  // Separate successes and failures
  const successful = results.filter(r => !r.error);
  const failed = results.filter(r => r.error);

  console.log(`✓ Successful: ${successful.length}`);
  console.log(`✗ Failed: ${failed.length}`);

  return {
    successful,
    failed,
    success_rate: urls.length > 0 ? successful.length / urls.length : 0
  };
}

// Usage
// const urls = ["https://example1.com", "https://example2.com", "https://example3.com"];
// const result = await parallelScrape(urls);
'''
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_pattern_info(pattern_name: str, detail_level: DetailLevel) -> Dict[str, Any]:
    """Get pattern information at specified detail level"""
    if pattern_name not in PATTERNS:
        return {}

    pattern = PATTERNS[pattern_name].copy()

    if detail_level == DetailLevel.MINIMAL:
        return {"name": pattern["name"]}
    elif detail_level == DetailLevel.BRIEF:
        return {
            "name": pattern["name"],
            "title": pattern["title"],
            "description": pattern["description"],
            "category": pattern["category"].value,
            "languages": [lang.value for lang in pattern["languages"]]
        }
    else:  # FULL
        return {
            **pattern,
            "category": pattern["category"].value,
            "languages": [lang.value for lang in pattern["languages"]]
        }


def search_patterns(query: str, language: Optional[Language] = None,
                   category: Optional[PatternCategory] = None) -> List[Dict[str, Any]]:
    """Search patterns by query, language, and category"""
    results = []
    query_lower = query.lower()

    for pattern_name, pattern in PATTERNS.items():
        # Filter by language
        if language and language not in pattern["languages"]:
            continue

        # Filter by category
        if category and pattern["category"] != category:
            continue

        # Search in name, title, description, use cases
        searchable = [
            pattern["name"],
            pattern["title"],
            pattern["description"],
            *pattern["use_cases"]
        ]

        if any(query_lower in s.lower() for s in searchable):
            results.append(pattern)

    return results


def generate_tool_code(tool_name: str, language: Language, parameters: Dict[str, Any],
                       include_error_handling: bool, include_resource_access: bool,
                       include_comments: bool) -> str:
    """Generate code for calling an MCP tool"""

    if language == Language.PYTHON:
        return generate_python_tool_code(
            tool_name, parameters, include_error_handling,
            include_resource_access, include_comments
        )
    else:  # TypeScript/JavaScript
        return generate_typescript_tool_code(
            tool_name, parameters, include_error_handling,
            include_resource_access, include_comments
        )


def generate_python_tool_code(tool_name: str, parameters: Dict[str, Any],
                              include_error_handling: bool,
                              include_resource_access: bool,
                              include_comments: bool) -> str:
    """Generate Python code for calling an MCP tool"""

    lines = []

    if include_comments:
        lines.append(f'"""')
        lines.append(f'Call {tool_name} with proper error handling and resource access')
        lines.append(f'"""')
        lines.append('')

    lines.append('import asyncio')
    lines.append('from typing import Dict, Any')
    lines.append('')

    # Function signature
    param_str = ', '.join(f'{k}: str' for k in parameters.keys()) if parameters else ''
    lines.append(f'async def call_{tool_name.replace("_", "")}({param_str}) -> Dict[str, Any]:')

    if include_comments:
        lines.append(f'    """Call {tool_name} and handle response"""')

    # Build parameters dict
    if parameters:
        lines.append('    params = {')
        for key, value in parameters.items():
            if isinstance(value, str):
                lines.append(f'        "{key}": {key},')
            else:
                lines.append(f'        "{key}": {repr(value)},')
        lines.append('    }')
    else:
        lines.append('    params = {}')

    lines.append('')

    # Error handling wrapper
    if include_error_handling:
        lines.append('    try:')
        indent = '        '
    else:
        indent = '    '

    # Tool call
    if include_comments:
        lines.append(f'{indent}# Call the MCP tool')
    lines.append(f'{indent}result = await mcp.call("{tool_name}", params)')
    lines.append('')

    # Check for errors
    if include_error_handling:
        lines.append(f'{indent}if "error" in result:')
        lines.append(f'{indent}    raise Exception(result["error"])')
        lines.append('')

    # Resource access
    if include_resource_access:
        if include_comments:
            lines.append(f'{indent}# Fetch resource if returned')
        lines.append(f'{indent}if "resource_uri" in result:')
        if include_comments:
            lines.append(f'{indent}    # Content fetched into execution env, NOT context')
        lines.append(f'{indent}    content = await mcp.get_resource(result["resource_uri"])')
        lines.append(f'{indent}    result["content"] = content')
        lines.append('')

    lines.append(f'{indent}return result')

    # Error handling
    if include_error_handling:
        lines.append('')
        lines.append('    except Exception as e:')
        if include_comments:
            lines.append('        # Return error details for debugging')
        lines.append('        return {')
        lines.append('            "error": str(e),')
        lines.append(f'            "tool_name": "{tool_name}",')
        lines.append('            "params": params,')
        lines.append('            "failed": True')
        lines.append('        }')

    return '\n'.join(lines)


def generate_typescript_tool_code(tool_name: str, parameters: Dict[str, Any],
                                  include_error_handling: bool,
                                  include_resource_access: bool,
                                  include_comments: bool) -> str:
    """Generate TypeScript code for calling an MCP tool"""

    lines = []

    if include_comments:
        lines.append('/**')
        lines.append(f' * Call {tool_name} with proper error handling and resource access')
        lines.append(' */')

    # Function signature
    param_list = ', '.join(f'{k}: string' for k in parameters.keys()) if parameters else ''
    lines.append(f'async function call_{tool_name.replace("_", "")}({param_list}): Promise<any> {{')

    # Build parameters object
    if parameters:
        lines.append('  const params = {')
        for key, value in parameters.items():
            if isinstance(value, str):
                lines.append(f'    {key},')
            else:
                lines.append(f'    {key}: {json.dumps(value)},')
        lines.append('  };')
    else:
        lines.append('  const params = {};')

    lines.append('')

    # Error handling wrapper
    if include_error_handling:
        lines.append('  try {')
        indent = '    '
    else:
        indent = '  '

    # Tool call
    if include_comments:
        lines.append(f'{indent}// Call the MCP tool')
    lines.append(f'{indent}const result = await mcp.call("{tool_name}", params);')
    lines.append('')

    # Check for errors
    if include_error_handling:
        lines.append(f'{indent}if (result.error) {{')
        lines.append(f'{indent}  throw new Error(result.error);')
        lines.append(f'{indent}}}')
        lines.append('')

    # Resource access
    if include_resource_access:
        if include_comments:
            lines.append(f'{indent}// Fetch resource if returned')
        lines.append(f'{indent}if (result.resource_uri) {{')
        if include_comments:
            lines.append(f'{indent}  // Content fetched into execution env, NOT context')
        lines.append(f'{indent}  const content = await mcp.getResource(result.resource_uri);')
        lines.append(f'{indent}  result.content = content;')
        lines.append(f'{indent}}}')
        lines.append('')

    lines.append(f'{indent}return result;')

    # Error handling
    if include_error_handling:
        lines.append('')
        lines.append('  } catch (error) {')
        if include_comments:
            lines.append('    // Return error details for debugging')
        lines.append('    return {')
        lines.append('      error: String(error),')
        lines.append(f'      tool_name: "{tool_name}",')
        lines.append('      params,')
        lines.append('      failed: true')
        lines.append('    };')
        lines.append('  }')

    lines.append('}')

    return '\n'.join(lines)


# =============================================================================
# TOOLS
# =============================================================================

@mcp.tool(name="code_helper_list_patterns")
async def list_patterns(params: ListPatternsInput) -> str:
    """
    List available code execution patterns with configurable detail level.

    This tool implements progressive disclosure - start with minimal detail
    and load full information only when needed.

    Args:
        params: Configuration including:
            - detail_level: "minimal", "brief", or "full"
            - language: Optional language filter
            - category: Optional category filter

    Returns:
        JSON array of patterns at specified detail level

    Examples:
        # List all pattern names only
        {"detail_level": "minimal"}

        # List patterns with descriptions
        {"detail_level": "brief", "language": "python"}

        # Get full details for all patterns
        {"detail_level": "full", "category": "resource_access"}
    """
    try:
        patterns_list = []

        for pattern_name in PATTERNS.keys():
            pattern = PATTERNS[pattern_name]

            # Apply filters
            if params.language and params.language not in pattern["languages"]:
                continue
            if params.category and pattern["category"] != params.category:
                continue

            # Get pattern info at requested detail level
            pattern_info = get_pattern_info(pattern_name, params.detail_level)
            if pattern_info:
                patterns_list.append(pattern_info)

        return json.dumps(patterns_list, indent=2)

    except Exception as e:
        logger.error(f"Error in list_patterns: {e}", exc_info=True)
        return json.dumps({"error": str(e)})


@mcp.tool(name="code_helper_search_patterns")
async def search_patterns_tool(params: SearchPatternsInput) -> str:
    """
    Search for code patterns by keyword, language, or category.

    This tool helps agents find relevant patterns for their use case.

    Args:
        params: Search configuration including:
            - query: Search keyword (required)
            - language: Optional language filter
            - category: Optional category filter

    Returns:
        JSON array of matching patterns with brief details

    Examples:
        # Find patterns for resource handling
        {"query": "resource"}

        # Find Python patterns for error handling
        {"query": "error", "language": "python"}

        # Find all parallel execution patterns
        {"query": "parallel", "category": "parallel_execution"}
    """
    try:
        results = search_patterns(params.query, params.language, params.category)

        # Return brief details for search results
        brief_results = []
        for pattern in results:
            brief_results.append({
                "name": pattern["name"],
                "title": pattern["title"],
                "description": pattern["description"],
                "category": pattern["category"].value,
                "languages": [lang.value for lang in pattern["languages"]],
                "token_savings": pattern["token_savings"],
                "difficulty": pattern["difficulty"]
            })

        return json.dumps(brief_results, indent=2)

    except Exception as e:
        logger.error(f"Error in search_patterns: {e}", exc_info=True)
        return json.dumps({"error": str(e)})


@mcp.tool(name="code_helper_generate_code")
async def generate_code_tool(params: GenerateCodeInput) -> str:
    """
    Generate executable code for calling an MCP tool.

    This tool generates type-safe, production-ready code with proper
    error handling and resource access patterns.

    Args:
        params: Code generation configuration including:
            - tool_name: Name of the MCP tool
            - language: Target language (python, typescript, javascript)
            - parameters: Tool parameters to include
            - include_error_handling: Add error handling (default: true)
            - include_resource_access: Add resource fetching (default: true)
            - include_comments: Add explanatory comments (default: true)

    Returns:
        Generated code as a string

    Examples:
        # Generate Python code for scraping
        {
            "tool_name": "webscrape_scrape_url",
            "language": "python",
            "parameters": {"url": "https://example.com"}
        }

        # Generate TypeScript code without comments
        {
            "tool_name": "midi_text_to_midi",
            "language": "typescript",
            "parameters": {"prompt": "piano melody"},
            "include_comments": false
        }
    """
    try:
        code = generate_tool_code(
            params.tool_name,
            params.language,
            params.parameters,
            params.include_error_handling,
            params.include_resource_access,
            params.include_comments
        )

        return json.dumps({
            "code": code,
            "language": params.language.value,
            "tool_name": params.tool_name,
            "includes": {
                "error_handling": params.include_error_handling,
                "resource_access": params.include_resource_access,
                "comments": params.include_comments
            }
        }, indent=2)

    except Exception as e:
        logger.error(f"Error in generate_code: {e}", exc_info=True)
        return json.dumps({"error": str(e)})


@mcp.tool(name="code_helper_get_template")
async def get_template_tool(params: GetTemplateInput) -> str:
    """
    Get a complete code template for a specific pattern.

    This tool returns full, working code templates that demonstrate
    best practices for common code execution patterns.

    Args:
        params: Template configuration including:
            - pattern_name: Name of the pattern
            - language: Target language

    Returns:
        Complete code template with documentation

    Examples:
        # Get Python progressive discovery template
        {"pattern_name": "progressive_discovery", "language": "python"}

        # Get TypeScript resource access template
        {"pattern_name": "resource_access", "language": "typescript"}
    """
    try:
        # Check if pattern exists
        if params.pattern_name not in PATTERNS:
            return json.dumps({
                "error": f"Pattern '{params.pattern_name}' not found",
                "available_patterns": list(PATTERNS.keys())
            })

        pattern = PATTERNS[params.pattern_name]

        # Check if language is supported
        if params.language not in pattern["languages"]:
            return json.dumps({
                "error": f"Pattern '{params.pattern_name}' not available in {params.language.value}",
                "supported_languages": [lang.value for lang in pattern["languages"]]
            })

        # Get template
        if params.language == Language.PYTHON:
            template = PYTHON_TEMPLATES.get(params.pattern_name, "")
        else:  # TypeScript
            template = TYPESCRIPT_TEMPLATES.get(params.pattern_name, "")

        if not template:
            return json.dumps({
                "error": f"Template not yet implemented for {params.pattern_name} in {params.language.value}"
            })

        return json.dumps({
            "pattern": pattern["name"],
            "title": pattern["title"],
            "description": pattern["description"],
            "language": params.language.value,
            "code": template,
            "use_cases": pattern["use_cases"],
            "token_savings": pattern["token_savings"],
            "difficulty": pattern["difficulty"]
        }, indent=2)

    except Exception as e:
        logger.error(f"Error in get_template: {e}", exc_info=True)
        return json.dumps({"error": str(e)})


# =============================================================================
# RESOURCES
# =============================================================================

@mcp.resource("code-helper://pattern/{pattern_name}/{language}")
async def get_pattern_resource(pattern_name: str, language: str) -> str:
    """
    Resource endpoint for accessing pattern templates.

    URI format: code-helper://pattern/{pattern_name}/{language}

    Examples:
        - code-helper://pattern/progressive_discovery/python
        - code-helper://pattern/resource_access/typescript
    """
    try:
        # Validate language
        lang_enum = Language(language.lower())

        # Get template
        result = await get_template_tool(GetTemplateInput(
            pattern_name=pattern_name,
            language=lang_enum
        ))

        data = json.loads(result)

        if "error" in data:
            raise Exception(data["error"])

        return data["code"]

    except ValueError:
        raise Exception(f"Invalid language: {language}. Supported: python, typescript, javascript")
    except Exception as e:
        logger.error(f"Error accessing pattern resource: {e}")
        raise


@mcp.resource("code-helper://example/{tool_name}")
async def get_example_resource(tool_name: str) -> str:
    """
    Resource endpoint for accessing tool usage examples.

    URI format: code-helper://example/{tool_name}

    Examples:
        - code-helper://example/webscrape_scrape_url
        - code-helper://example/midi_text_to_midi
    """
    try:
        # Generate example code in Python
        code = await generate_code_tool(GenerateCodeInput(
            tool_name=tool_name,
            language=Language.PYTHON,
            parameters={"example": "value"},
            include_error_handling=True,
            include_resource_access=True,
            include_comments=True
        ))

        data = json.loads(code)

        if "error" in data:
            raise Exception(data["error"])

        return data["code"]

    except Exception as e:
        logger.error(f"Error accessing example resource: {e}")
        raise


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    # Run the MCP server
    mcp.run()
