/**
 * Code Execution Helper MCP Tools
 *
 * This module provides TypeScript definitions for all code execution helper tools.
 * These tools help agents write efficient code that calls other MCP tools.
 *
 * @module code_execution_helper/tools
 */

export * from "./list_patterns";
export * from "./search_patterns";
export * from "./generate_code";
export * from "./get_template";

/**
 * Tool categories for filtering and search
 */
export type ToolCategory = "discovery" | "code_generation";

/**
 * Pattern categories for code patterns
 */
export type PatternCategory =
  | "discovery"
  | "resource_access"
  | "error_handling"
  | "parallel_execution"
  | "data_management"
  | "pii_handling"
  | "caching"
  | "tool_composition";

/**
 * Supported programming languages
 */
export type SupportedLanguage = "python" | "typescript" | "javascript";

/**
 * Discovery metadata for all tools
 */
export const TOOLS = {
  discovery: [
    "code_helper_list_patterns",
    "code_helper_search_patterns",
  ],
  code_generation: [
    "code_helper_generate_code",
    "code_helper_get_template",
  ],
} as const;

/**
 * Resource URI patterns
 */
export const RESOURCES = {
  pattern_template: "code-helper://pattern/{pattern_name}/{language}",
  tool_example: "code-helper://example/{tool_name}",
} as const;

/**
 * Search for tools by keyword
 *
 * @param query - Search term
 * @param category - Optional category filter
 * @returns Array of matching tool names
 */
export function searchTools(
  query: string,
  category?: ToolCategory
): string[] {
  const allTools = category ? TOOLS[category] : Object.values(TOOLS).flat();
  const queryLower = query.toLowerCase();

  return allTools.filter((tool) => tool.toLowerCase().includes(queryLower));
}

/**
 * Get tools by category
 *
 * @param category - Tool category
 * @returns Array of tool names in that category
 */
export function getToolsByCategory(
  category: ToolCategory
): readonly string[] {
  return TOOLS[category];
}

/**
 * Available code patterns
 */
export const PATTERNS = [
  "progressive_discovery",
  "resource_access",
  "error_handling_retry",
  "parallel_execution",
  "data_chunking",
  "pii_tokenization",
  "caching_memoization",
  "tool_composition",
] as const;

export type PatternName = (typeof PATTERNS)[number];
