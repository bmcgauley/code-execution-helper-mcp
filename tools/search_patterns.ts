/**
 * Search for code execution patterns
 *
 * Find patterns by keyword, language, or category.
 * Returns brief details for all matching patterns.
 *
 * @category discovery
 */
export interface SearchPatternsParams {
  /**
   * Search query to match against:
   * - Pattern name
   * - Pattern title
   * - Description
   * - Use cases
   *
   * Examples: "resource", "error handling", "parallel", "cache"
   */
  query: string;

  /** Filter results by programming language */
  language?: "python" | "typescript" | "javascript";

  /** Filter results by category */
  category?:
    | "discovery"
    | "resource_access"
    | "error_handling"
    | "parallel_execution"
    | "data_management"
    | "pii_handling"
    | "caching"
    | "tool_composition";
}

export interface SearchPatternsResult {
  /** Pattern name (unique identifier) */
  name: string;

  /** Human-readable title */
  title: string;

  /** Brief description of the pattern */
  description: string;

  /** Pattern category */
  category: string;

  /** Supported languages */
  languages: string[];

  /** Estimated token savings (e.g., "98%") */
  token_savings: string;

  /** Difficulty level */
  difficulty: "beginner" | "intermediate" | "advanced";
}
