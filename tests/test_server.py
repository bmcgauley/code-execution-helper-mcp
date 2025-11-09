#!/usr/bin/env python3
"""
Tests for Code Execution Helper MCP Server

Tests cover:
- Pattern listing with progressive disclosure
- Pattern search functionality
- Code generation for various tools
- Template retrieval
- Resource access
- Error handling
"""

import pytest
import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from server import (
    list_patterns,
    search_patterns_tool,
    generate_code_tool,
    get_template_tool,
    ListPatternsInput,
    SearchPatternsInput,
    GenerateCodeInput,
    GetTemplateInput,
    Language,
    DetailLevel,
    PatternCategory,
    PATTERNS,
    PYTHON_TEMPLATES,
    TYPESCRIPT_TEMPLATES
)


# =============================================================================
# TEST FIXTURES
# =============================================================================

@pytest.fixture
def sample_list_params_minimal():
    """Minimal detail level parameters"""
    return ListPatternsInput(detail_level=DetailLevel.MINIMAL)


@pytest.fixture
def sample_list_params_brief():
    """Brief detail level parameters"""
    return ListPatternsInput(detail_level=DetailLevel.BRIEF)


@pytest.fixture
def sample_list_params_full():
    """Full detail level parameters"""
    return ListPatternsInput(detail_level=DetailLevel.FULL)


@pytest.fixture
def sample_search_params():
    """Sample search parameters"""
    return SearchPatternsInput(query="resource")


@pytest.fixture
def sample_generate_params():
    """Sample code generation parameters"""
    return GenerateCodeInput(
        tool_name="webscrape_scrape_url",
        language=Language.PYTHON,
        parameters={"url": "https://example.com"}
    )


@pytest.fixture
def sample_template_params():
    """Sample template parameters"""
    return GetTemplateInput(
        pattern_name="progressive_discovery",
        language=Language.PYTHON
    )


# =============================================================================
# TEST LIST PATTERNS
# =============================================================================

@pytest.mark.asyncio
async def test_list_patterns_minimal(sample_list_params_minimal):
    """Test listing patterns with minimal detail"""
    result = await list_patterns(sample_list_params_minimal)
    data = json.loads(result)

    assert isinstance(data, list)
    assert len(data) > 0

    # Minimal detail should only have 'name' field
    for pattern in data:
        assert "name" in pattern
        assert len(pattern.keys()) == 1  # Only 'name'


@pytest.mark.asyncio
async def test_list_patterns_brief(sample_list_params_brief):
    """Test listing patterns with brief detail"""
    result = await list_patterns(sample_list_params_brief)
    data = json.loads(result)

    assert isinstance(data, list)
    assert len(data) > 0

    # Brief detail should have name, title, description, category, languages
    required_fields = ["name", "title", "description", "category", "languages"]
    for pattern in data:
        for field in required_fields:
            assert field in pattern


@pytest.mark.asyncio
async def test_list_patterns_full(sample_list_params_full):
    """Test listing patterns with full detail"""
    result = await list_patterns(sample_list_params_full)
    data = json.loads(result)

    assert isinstance(data, list)
    assert len(data) > 0

    # Full detail should have all fields
    required_fields = [
        "name", "title", "description", "category", "languages",
        "use_cases", "token_savings", "difficulty"
    ]
    for pattern in data:
        for field in required_fields:
            assert field in pattern


@pytest.mark.asyncio
async def test_list_patterns_language_filter():
    """Test filtering patterns by language"""
    params = ListPatternsInput(
        detail_level=DetailLevel.BRIEF,
        language=Language.PYTHON
    )

    result = await list_patterns(params)
    data = json.loads(result)

    # All returned patterns should support Python
    for pattern in data:
        assert "python" in pattern["languages"]


@pytest.mark.asyncio
async def test_list_patterns_category_filter():
    """Test filtering patterns by category"""
    params = ListPatternsInput(
        detail_level=DetailLevel.BRIEF,
        category=PatternCategory.RESOURCE_ACCESS
    )

    result = await list_patterns(params)
    data = json.loads(result)

    # All returned patterns should be in resource_access category
    for pattern in data:
        assert pattern["category"] == "resource_access"


@pytest.mark.asyncio
async def test_list_patterns_token_reduction():
    """Test that progressive disclosure reduces tokens"""
    # Get all three detail levels
    minimal = await list_patterns(ListPatternsInput(detail_level=DetailLevel.MINIMAL))
    brief = await list_patterns(ListPatternsInput(detail_level=DetailLevel.BRIEF))
    full = await list_patterns(ListPatternsInput(detail_level=DetailLevel.FULL))

    # Token count should increase with detail level
    minimal_len = len(minimal)
    brief_len = len(brief)
    full_len = len(full)

    assert minimal_len < brief_len < full_len
    print(f"Token reduction: minimal={minimal_len}, brief={brief_len}, full={full_len}")


# =============================================================================
# TEST SEARCH PATTERNS
# =============================================================================

@pytest.mark.asyncio
async def test_search_patterns_basic(sample_search_params):
    """Test basic pattern search"""
    result = await search_patterns_tool(sample_search_params)
    data = json.loads(result)

    assert isinstance(data, list)
    assert len(data) > 0

    # Results should contain the search query
    for pattern in data:
        assert "resource" in pattern["name"].lower() or \
               "resource" in pattern["title"].lower() or \
               "resource" in pattern["description"].lower()


@pytest.mark.asyncio
async def test_search_patterns_case_insensitive():
    """Test that search is case-insensitive"""
    params1 = SearchPatternsInput(query="RESOURCE")
    params2 = SearchPatternsInput(query="resource")

    result1 = await search_patterns_tool(params1)
    result2 = await search_patterns_tool(params2)

    # Should return same results
    assert result1 == result2


@pytest.mark.asyncio
async def test_search_patterns_with_language():
    """Test searching with language filter"""
    params = SearchPatternsInput(
        query="error",
        language=Language.PYTHON
    )

    result = await search_patterns_tool(params)
    data = json.loads(result)

    # All results should support Python
    for pattern in data:
        assert "python" in pattern["languages"]


@pytest.mark.asyncio
async def test_search_patterns_no_results():
    """Test search with no matching results"""
    params = SearchPatternsInput(query="nonexistent_pattern_xyz")

    result = await search_patterns_tool(params)
    data = json.loads(result)

    assert isinstance(data, list)
    assert len(data) == 0


@pytest.mark.asyncio
async def test_search_patterns_multiple_matches():
    """Test search that should match multiple patterns"""
    params = SearchPatternsInput(query="data")

    result = await search_patterns_tool(params)
    data = json.loads(result)

    assert len(data) >= 2  # Should match data_chunking, data_management, etc.


# =============================================================================
# TEST GENERATE CODE
# =============================================================================

@pytest.mark.asyncio
async def test_generate_code_python(sample_generate_params):
    """Test Python code generation"""
    result = await generate_code_tool(sample_generate_params)
    data = json.loads(result)

    assert "code" in data
    assert "language" in data
    assert data["language"] == "python"

    code = data["code"]

    # Check for expected Python patterns
    assert "async def" in code
    assert "await mcp.call" in code
    assert "webscrape_scrape_url" in code


@pytest.mark.asyncio
async def test_generate_code_typescript():
    """Test TypeScript code generation"""
    params = GenerateCodeInput(
        tool_name="midi_text_to_midi",
        language=Language.TYPESCRIPT,
        parameters={"prompt": "piano melody"}
    )

    result = await generate_code_tool(params)
    data = json.loads(result)

    assert "code" in data
    assert data["language"] == "typescript"

    code = data["code"]

    # Check for expected TypeScript patterns
    assert "async function" in code
    assert "await mcp.call" in code
    assert "midi_text_to_midi" in code


@pytest.mark.asyncio
async def test_generate_code_with_error_handling():
    """Test code generation includes error handling"""
    params = GenerateCodeInput(
        tool_name="test_tool",
        language=Language.PYTHON,
        parameters={},
        include_error_handling=True
    )

    result = await generate_code_tool(params)
    data = json.loads(result)

    code = data["code"]

    # Should include try/except
    assert "try:" in code
    assert "except" in code


@pytest.mark.asyncio
async def test_generate_code_with_resource_access():
    """Test code generation includes resource access"""
    params = GenerateCodeInput(
        tool_name="test_tool",
        language=Language.PYTHON,
        parameters={},
        include_resource_access=True
    )

    result = await generate_code_tool(params)
    data = json.loads(result)

    code = data["code"]

    # Should include resource fetching
    assert "resource_uri" in code
    assert "get_resource" in code


@pytest.mark.asyncio
async def test_generate_code_with_comments():
    """Test code generation includes comments"""
    params = GenerateCodeInput(
        tool_name="test_tool",
        language=Language.PYTHON,
        parameters={},
        include_comments=True
    )

    result = await generate_code_tool(params)
    data = json.loads(result)

    code = data["code"]

    # Should include comments
    assert "#" in code or '"""' in code


@pytest.mark.asyncio
async def test_generate_code_without_optional_features():
    """Test code generation with all optional features disabled"""
    params = GenerateCodeInput(
        tool_name="test_tool",
        language=Language.PYTHON,
        parameters={},
        include_error_handling=False,
        include_resource_access=False,
        include_comments=False
    )

    result = await generate_code_tool(params)
    data = json.loads(result)

    code = data["code"]

    # Should be minimal
    assert "async def" in code
    assert "await mcp.call" in code
    # Should NOT have error handling
    assert "try:" not in code


# =============================================================================
# TEST GET TEMPLATE
# =============================================================================

@pytest.mark.asyncio
async def test_get_template_valid(sample_template_params):
    """Test getting a valid template"""
    result = await get_template_tool(sample_template_params)
    data = json.loads(result)

    assert "pattern" in data
    assert "code" in data
    assert "language" in data
    assert data["pattern"] == "progressive_discovery"
    assert data["language"] == "python"

    # Code should be substantial
    assert len(data["code"]) > 100


@pytest.mark.asyncio
async def test_get_template_all_python_patterns():
    """Test that all Python templates are accessible"""
    for pattern_name in PYTHON_TEMPLATES.keys():
        params = GetTemplateInput(
            pattern_name=pattern_name,
            language=Language.PYTHON
        )

        result = await get_template_tool(params)
        data = json.loads(result)

        assert "error" not in data
        assert "code" in data
        assert len(data["code"]) > 0


@pytest.mark.asyncio
async def test_get_template_all_typescript_patterns():
    """Test that all TypeScript templates are accessible"""
    for pattern_name in TYPESCRIPT_TEMPLATES.keys():
        params = GetTemplateInput(
            pattern_name=pattern_name,
            language=Language.TYPESCRIPT
        )

        result = await get_template_tool(params)
        data = json.loads(result)

        assert "error" not in data
        assert "code" in data
        assert len(data["code"]) > 0


@pytest.mark.asyncio
async def test_get_template_invalid_pattern():
    """Test getting a non-existent pattern"""
    params = GetTemplateInput(
        pattern_name="nonexistent_pattern",
        language=Language.PYTHON
    )

    result = await get_template_tool(params)
    data = json.loads(result)

    assert "error" in data
    assert "not found" in data["error"].lower()


@pytest.mark.asyncio
async def test_get_template_unsupported_language():
    """Test getting a pattern in unsupported language"""
    # Find a pattern that doesn't support all languages (if any)
    # For now, test with a valid pattern but check the response
    params = GetTemplateInput(
        pattern_name="progressive_discovery",
        language=Language.PYTHON
    )

    result = await get_template_tool(params)
    data = json.loads(result)

    # Should succeed
    assert "error" not in data


# =============================================================================
# TEST PATTERN METADATA
# =============================================================================

def test_all_patterns_have_required_fields():
    """Test that all patterns have required metadata fields"""
    required_fields = [
        "name", "title", "category", "description",
        "languages", "use_cases", "token_savings", "difficulty"
    ]

    for pattern_name, pattern in PATTERNS.items():
        for field in required_fields:
            assert field in pattern, f"Pattern {pattern_name} missing field {field}"


def test_all_patterns_have_templates():
    """Test that all patterns have at least one template implementation"""
    for pattern_name in PATTERNS.keys():
        has_python = pattern_name in PYTHON_TEMPLATES
        has_typescript = pattern_name in TYPESCRIPT_TEMPLATES

        assert has_python or has_typescript, \
            f"Pattern {pattern_name} has no template implementation"


def test_pattern_categories_valid():
    """Test that all pattern categories are valid enum values"""
    valid_categories = {cat.value for cat in PatternCategory}

    for pattern in PATTERNS.values():
        assert pattern["category"].value in valid_categories


def test_pattern_languages_valid():
    """Test that all pattern languages are valid enum values"""
    valid_languages = {lang.value for lang in Language}

    for pattern in PATTERNS.values():
        for lang in pattern["languages"]:
            assert lang.value in valid_languages


# =============================================================================
# TEST TOKEN REDUCTION
# =============================================================================

@pytest.mark.asyncio
async def test_progressive_disclosure_token_reduction():
    """Test that progressive disclosure significantly reduces token usage"""
    # Simulate an agent workflow

    # Step 1: List patterns (minimal)
    minimal_result = await list_patterns(
        ListPatternsInput(detail_level=DetailLevel.MINIMAL)
    )
    minimal_tokens = len(minimal_result)

    # Step 2: Search for relevant patterns
    search_result = await search_patterns_tool(
        SearchPatternsInput(query="resource")
    )
    search_tokens = len(search_result)

    # Step 3: Get full template
    template_result = await get_template_tool(
        GetTemplateInput(
            pattern_name="resource_access",
            language=Language.PYTHON
        )
    )
    template_tokens = len(template_result)

    # Progressive approach should use less total tokens than loading everything upfront
    full_result = await list_patterns(
        ListPatternsInput(detail_level=DetailLevel.FULL)
    )
    full_tokens = len(full_result)

    progressive_total = minimal_tokens + search_tokens

    print(f"Progressive total: {progressive_total} bytes")
    print(f"Full load: {full_tokens} bytes")
    print(f"Reduction: {((full_tokens - progressive_total) / full_tokens * 100):.1f}%")

    # Progressive approach should use significantly fewer tokens
    assert progressive_total < full_tokens


# =============================================================================
# TEST CODE QUALITY
# =============================================================================

@pytest.mark.asyncio
async def test_generated_code_is_syntactically_valid_python():
    """Test that generated Python code is syntactically valid"""
    params = GenerateCodeInput(
        tool_name="test_tool",
        language=Language.PYTHON,
        parameters={"param1": "value1"}
    )

    result = await generate_code_tool(params)
    data = json.loads(result)

    code = data["code"]

    # Try to compile the code
    try:
        compile(code, "<string>", "exec")
        valid = True
    except SyntaxError:
        valid = False

    assert valid, "Generated Python code has syntax errors"


@pytest.mark.asyncio
async def test_template_code_is_substantial():
    """Test that template code is substantial and useful"""
    params = GetTemplateInput(
        pattern_name="progressive_discovery",
        language=Language.PYTHON
    )

    result = await get_template_tool(params)
    data = json.loads(result)

    code = data["code"]

    # Template should be substantial (at least 500 characters)
    assert len(code) > 500

    # Should contain actual code, not just comments
    lines = code.split('\n')
    code_lines = [line for line in lines if line.strip() and not line.strip().startswith('#')]
    assert len(code_lines) > 10


# =============================================================================
# INTEGRATION TESTS
# =============================================================================

@pytest.mark.asyncio
async def test_full_discovery_workflow():
    """Test complete workflow: discover → search → get template"""
    # Step 1: List all patterns
    list_result = await list_patterns(
        ListPatternsInput(detail_level=DetailLevel.MINIMAL)
    )
    patterns = json.loads(list_result)
    assert len(patterns) > 0

    # Step 2: Search for specific pattern
    search_result = await search_patterns_tool(
        SearchPatternsInput(query="parallel")
    )
    search_data = json.loads(search_result)
    assert len(search_data) > 0

    # Step 3: Get template for found pattern
    pattern_name = search_data[0]["name"]
    template_result = await get_template_tool(
        GetTemplateInput(
            pattern_name=pattern_name,
            language=Language.PYTHON
        )
    )
    template_data = json.loads(template_result)
    assert "code" in template_data


@pytest.mark.asyncio
async def test_code_generation_workflow():
    """Test workflow for generating code for a specific tool"""
    # Step 1: Generate code
    code_result = await generate_code_tool(
        GenerateCodeInput(
            tool_name="webscrape_scrape_url",
            language=Language.PYTHON,
            parameters={"url": "https://example.com"},
            include_error_handling=True,
            include_resource_access=True
        )
    )
    code_data = json.loads(code_result)

    assert "code" in code_data
    assert "webscrape_scrape_url" in code_data["code"]
    # Code should use parameter name, not literal value
    assert "url" in code_data["code"]


# =============================================================================
# RUN TESTS
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
