/**
 * Get a complete code template for a specific pattern
 *
 * Returns full, working code templates that demonstrate best practices
 * for common code execution patterns.
 *
 * @category code_generation
 */
export interface GetTemplateParams {
  /**
   * Name of the pattern template to retrieve
   *
   * Available patterns:
   * - "progressive_discovery": Incremental tool discovery
   * - "resource_access": Keep large data out of context
   * - "error_handling_retry": Retry with exponential backoff
   * - "parallel_execution": Concurrent tool calls
   * - "data_chunking": Process large datasets in chunks
   * - "pii_tokenization": Tokenize sensitive data
   * - "caching_memoization": Cache expensive operations
   * - "tool_composition": Chain tools into pipelines
   */
  pattern_name: string;

  /**
   * Target programming language
   */
  language: "python" | "typescript" | "javascript";
}

export interface GetTemplateResult {
  /** Pattern name */
  pattern: string;

  /** Human-readable title */
  title: string;

  /** Pattern description */
  description: string;

  /** Target language */
  language: string;

  /** Complete, executable code template */
  code: string;

  /** Common use cases */
  use_cases: string[];

  /** Estimated token savings */
  token_savings: string;

  /** Difficulty level */
  difficulty: "beginner" | "intermediate" | "advanced";
}
