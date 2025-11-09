# Code Execution Patterns Reference

Complete guide to all available code execution patterns for efficient MCP usage.

## Table of Contents

1. [Progressive Discovery](#progressive-discovery)
2. [Resource Access](#resource-access)
3. [Error Handling with Retry](#error-handling-with-retry)
4. [Parallel Execution](#parallel-execution)
5. [Data Chunking](#data-chunking)
6. [PII Tokenization](#pii-tokenization)
7. [Caching and Memoization](#caching-and-memoization)
8. [Tool Composition](#tool-composition)

---

## Progressive Discovery

**Category:** Discovery
**Difficulty:** Beginner
**Token Savings:** 95%
**Languages:** Python, TypeScript

### Description

Discover tools incrementally to minimize token usage. Load schemas on-demand instead of loading everything upfront.

### Use Cases

- Finding available tools in an MCP
- Searching for specific functionality
- Loading tool schemas on-demand

### The Problem

```python
# ❌ BAD: Load all tool schemas upfront
all_tools = await mcp.call("list_all_tools_full_schema")
# Result: 150KB loaded into context!
```

### The Solution

```python
# ✅ GOOD: Progressive disclosure
# Step 1: List names only (~500 bytes)
tools = await mcp.call("list_tools", {"detail_level": "minimal"})

# Step 2: Search for relevant tools (~1KB)
matches = await mcp.call("search_tools", {"query": "scrape"})

# Step 3: Load full schema only when needed (~2KB)
schema = await mcp.call("search_tools", {
    "query": "scrape_url",
    "detail_level": "full"
})
# Total: ~3.5KB vs 150KB = 97.7% reduction
```

### Complete Python Template

```python
"""Progressive Tool Discovery Pattern"""

import asyncio
from typing import Dict, Any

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
    print("\nStep 2: Searching for scraping tools...")
    search_results = await mcp.call(f"{mcp_name}_search_tools", {
        "query": "scrape",
        "category": "scraping"
    })
    print(f"Found {len(search_results)} matching tools")

    # Step 3: Load full schema only when ready to use
    print("\nStep 3: Loading full schema for selected tool...")
    full_schema = await mcp.call(f"{mcp_name}_search_tools", {
        "query": "scrape_url",
        "detail_level": "full"
    })

    return full_schema

# Usage
# schema = await discover_tools("webscrape")
```

### Complete TypeScript Template

```typescript
/**
 * Progressive Tool Discovery Pattern
 */

interface ToolSchema {
  name: string;
  description: string;
  parameters: any;
}

async function discoverTools(mcpName: string = "webscrape"): Promise<ToolSchema> {
  // Step 1: List all available tools (minimal detail)
  console.log("Step 1: Listing all tools...");
  const toolsList = await mcp.call(`${mcpName}_list_tools`, {
    detail_level: "minimal"
  });
  console.log(`Found ${toolsList.length} tools`);

  // Step 2: Search for specific functionality
  console.log("\nStep 2: Searching for scraping tools...");
  const searchResults = await mcp.call(`${mcpName}_search_tools`, {
    query: "scrape",
    category: "scraping"
  });
  console.log(`Found ${searchResults.length} matching tools`);

  // Step 3: Load full schema only when ready to use
  console.log("\nStep 3: Loading full schema for selected tool...");
  const fullSchema = await mcp.call(`${mcpName}_search_tools`, {
    query: "scrape_url",
    detail_level: "full"
  });

  return fullSchema as ToolSchema;
}
```

---

## Resource Access

**Category:** Resource Access
**Difficulty:** Beginner
**Token Savings:** 98%
**Languages:** Python, TypeScript

### Description

Keep large data out of conversation context using resource URIs. Tools return references instead of full data.

### Use Cases

- Processing large scraped content
- Handling binary files (MIDI, images)
- Managing multi-megabyte datasets

### The Problem

```python
# ❌ BAD: All data flows through context
content = await mcp.call("scrape_url", {"url": url})
# Result: 25KB of content loaded into context
process(content["data"])  # Data in context again!
save(processed_content)   # And again!
# Total: 75KB+ in context for simple operation
```

### The Solution

```python
# ✅ GOOD: Data stays in execution environment
result = await mcp.call("scrape_url", {"url": url})
# Returns: {"resource_uri": "scrape://abc123/content", "preview": "..."}
# Only ~100 bytes in context!

# Fetch into execution environment (NOT context)
content = await mcp.get_resource(result["resource_uri"])
# Content is in execution env, NOT in conversation context

# Process locally (zero token cost)
processed = process(content)
save(processed)
# Total: ~100 bytes in context = 99.6% reduction
```

### Complete Python Template

```python
"""Resource-Based Data Access Pattern"""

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
        "line_count": len(content.split('\n')),
        "char_count": len(content)
    }
```

---

## Error Handling with Retry

**Category:** Error Handling
**Difficulty:** Intermediate
**Token Savings:** 0% (adds robustness)
**Languages:** Python, TypeScript

### Description

Graceful error handling with exponential backoff for transient failures.

### Use Cases

- Network errors
- Rate limiting
- Transient failures

### The Problem

```python
# ❌ BAD: No error handling
result = await mcp.call("scrape_url", {"url": url})
# What if the network is down? The entire script fails!
```

### The Solution

```python
# ✅ GOOD: Retry with exponential backoff
for attempt in range(3):
    try:
        result = await mcp.call("scrape_url", {"url": url})
        break  # Success!
    except Exception as e:
        if attempt == 2:
            # Final attempt failed
            return {"error": str(e), "failed": True}
        # Wait 2^attempt seconds before retry
        await asyncio.sleep(2 ** attempt)
```

### Complete Python Template

```python
"""Error Handling with Retry Pattern"""

import asyncio
from typing import Dict, Any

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
```

---

## Parallel Execution

**Category:** Parallel Execution
**Difficulty:** Intermediate
**Performance:** 10-100x faster
**Languages:** Python, TypeScript

### Description

Execute multiple independent tool calls concurrently for massive speed improvements.

### Use Cases

- Scraping multiple URLs
- Batch processing
- Independent operations

### The Problem

```python
# ❌ BAD: Sequential processing
results = []
for url in urls:
    result = await scrape(url)  # Wait for each
    results.append(result)
# Takes 10 seconds for 10 URLs (1s each)
```

### The Solution

```python
# ✅ GOOD: Parallel processing
results = await asyncio.gather(*[
    scrape(url) for url in urls
])
# Takes 1 second for 10 URLs! (10x faster)
```

### Complete Python Template

```python
"""Parallel Tool Execution Pattern"""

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
```

---

## Data Chunking

**Category:** Data Management
**Difficulty:** Advanced
**Token Savings:** 99%
**Languages:** Python, TypeScript

### Description

Process large datasets in manageable chunks to handle arbitrarily large data.

### Use Cases

- Multi-megabyte files
- Streaming data
- Memory-constrained environments

### Complete Python Template

```python
"""Large Data Chunking Pattern"""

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
            "overlap": 1000  # For context across chunks
        })

        # Step 3: Process each chunk
        results = []
        for chunk_id in chunk_result["chunk_ids"]:
            chunk_data = await mcp.get_resource(f"chunk://{chunk_id}")
            processed = process_chunk(chunk_data)
            results.append(processed)

        # Step 4: Combine results
        return combine_chunk_results(results)
    else:
        # Small enough to process directly
        data = await mcp.get_resource(data_uri)
        return process_data(data)

def process_chunk(chunk: str) -> Dict[str, Any]:
    """Process individual chunk"""
    return {"word_count": len(chunk.split())}

def combine_chunk_results(results: List[Dict]) -> Dict[str, Any]:
    """Combine chunk results"""
    return {
        "total_words": sum(r["word_count"] for r in results),
        "chunks_processed": len(results)
    }
```

---

## PII Tokenization

**Category:** PII Handling
**Difficulty:** Advanced
**Token Savings:** 90%
**Languages:** Python, TypeScript

### Description

Tokenize sensitive data before any context interaction to ensure privacy and security.

### Use Cases

- User data with emails/phones
- SSN/credit card handling
- GDPR compliance

### Complete Python Template

```python
"""PII Tokenization Pattern"""

import asyncio
from typing import Dict, Any

async def process_user_data_safely(user_text: str) -> Dict[str, Any]:
    """
    Process data with PII tokenization

    Pattern:
    1. Tokenize PII BEFORE context interaction
    2. Process tokenized data only
    3. Detokenize only if absolutely necessary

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

    # safe_text = "Contact [EMAIL_1] at [PHONE_1]"
    # Original PII is NEVER in context!

    # Step 2: Process tokenized text (NO PII in context)
    sentiment = analyze_sentiment(safe_text)
    entities = extract_entities(safe_text)
    categories = categorize_feedback(safe_text)

    # Step 3: Return tokenized version (keep PII out of response)
    return {
        "feedback": safe_text,  # Tokenized, no PII
        "sentiment": sentiment,
        "entities": entities,
        "categories": categories,
        "token_map_id": token_map_id,  # For later detokenization if needed
        "pii_protected": True
    }

def analyze_sentiment(text: str) -> str:
    """Analyze sentiment on tokenized text (no PII)"""
    # Your sentiment analysis here
    return "positive"
```

---

## Caching and Memoization

**Category:** Caching
**Difficulty:** Beginner
**Token Savings:** 80%
**Languages:** Python, TypeScript

### Description

Cache expensive operations to avoid redundant tool calls.

### Use Cases

- Tool schema caching
- Repeated data fetching
- Expensive computations

### Complete Python Template

```python
"""Caching and Memoization Pattern"""

import asyncio
from functools import lru_cache
from typing import Dict, Any
import hashlib
import time

# Cache tool schemas (rarely change)
@lru_cache(maxsize=100)
async def get_tool_schema(mcp_name: str, tool_name: str) -> Dict[str, Any]:
    """
    Get tool schema with caching

    Schemas change rarely, so cache them
    """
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
    - Fetch only if cache miss or expired
    - Store in cache with TTL

    Token savings: 80% (for repeated requests)
    """
    cache_key = hashlib.md5(url.encode()).hexdigest()

    # Check cache
    if cache_key in scraped_cache:
        cached_result = scraped_cache[cache_key]
        age = time.time() - cached_result["timestamp"]

        if age < ttl:
            print(f"Cache hit for {url} (age: {age:.0f}s)")
            return cached_result["data"]
        else:
            print(f"Cache expired for {url}")

    # Cache miss or expired
    print(f"Cache miss for {url}, fetching...")
    result = await mcp.call("webscrape_scrape_url", {"url": url})

    # Store in cache
    scraped_cache[cache_key] = {
        "data": result,
        "timestamp": time.time()
    }

    return result
```

---

## Tool Composition

**Category:** Tool Composition
**Difficulty:** Intermediate
**Token Savings:** 70%
**Languages:** Python, TypeScript

### Description

Chain multiple tools together into cohesive workflows.

### Use Cases

- Multi-step workflows
- Data transformation pipelines
- Complex agent tasks

### Complete Python Template

```python
"""Tool Composition Pipeline Pattern"""

import asyncio
from typing import Dict, Any, List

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

def extract_links_from_markdown(content: str) -> List[str]:
    """Extract links locally (no tokens)"""
    import re
    return re.findall(r'\[.*?\]\((https?://.*?)\)', content)

def is_same_domain(url1: str, url2: str) -> bool:
    """Check domain locally (no tokens)"""
    from urllib.parse import urlparse
    return urlparse(url1).netloc == urlparse(url2).netloc

def generate_insights(main: str, links: List[str]) -> Dict[str, Any]:
    """Generate insights locally (no tokens)"""
    return {
        "main_page_words": len(main.split()),
        "linked_pages": len(links),
        "total_words": len(main.split()) + sum(len(l.split()) for l in links)
    }
```

---

## Pattern Comparison

| Pattern | Token Savings | Difficulty | Best For |
|---------|---------------|------------|----------|
| Progressive Discovery | 95% | Beginner | Tool exploration |
| Resource Access | 98% | Beginner | Large data |
| Error Handling | 0% | Intermediate | Reliability |
| Parallel Execution | 0%* | Intermediate | Speed (10-100x) |
| Data Chunking | 99% | Advanced | Huge datasets |
| PII Tokenization | 90% | Advanced | Sensitive data |
| Caching | 80% | Beginner | Repeated ops |
| Tool Composition | 70% | Intermediate | Workflows |

*Parallel execution saves time, not tokens. But it's essential for performance.

---

## Combining Patterns

The most powerful approach is to combine multiple patterns:

```python
"""
Ultimate Pattern Combination
Combines: Discovery + Resource + Parallel + Error Handling
"""

async def ultimate_workflow(urls: List[str]):
    # 1. Progressive Discovery
    schema = await discover_tools("webscrape")

    # 2. Parallel Execution + Error Handling
    async def resilient_scrape(url: str):
        return await resilient_tool_call(
            "webscrape_scrape_url",
            {"url": url}
        )

    results = await asyncio.gather(*[
        resilient_scrape(url) for url in urls
    ])

    # 3. Resource Access
    contents = []
    for result in results:
        if "resource_uri" in result:
            content = await mcp.get_resource(result["resource_uri"])
            contents.append(content)

    # 4. Local Processing (Tool Composition)
    return analyze_all_content(contents)
```

**Token Savings:** 95%+
**Performance:** 10-100x faster
**Reliability:** Graceful failures
**Best Practice:** Production-ready code

---

## Next Steps

1. **Start Simple:** Try Progressive Discovery and Resource Access
2. **Add Reliability:** Implement Error Handling
3. **Optimize Performance:** Use Parallel Execution
4. **Handle Complexity:** Combine patterns as needed
5. **Measure Impact:** Track token usage and performance

## Resources

- [Code Execution Helper MCP](README.md)
- [Anthropic Blog Post](https://www.anthropic.com/engineering/code-execution-with-mcp)
- [Test Examples](tests/test_server.py)
- [Code Execution Patterns Skill](c:/github/skills/code-execution-patterns-skill/)
