/**
 * List available code execution patterns
 *
 * Returns patterns at configurable detail levels to minimize token usage.
 * Use progressive disclosure: start minimal, load full details only when needed.
 *
 * @category discovery
 * @returns_minimal true
 */
export interface ListPatternsParams {
  /**
   * Level of detail to return
   * - "minimal": Pattern names only (~100 bytes)
   * - "brief": Names + descriptions (~1KB)
   * - "full": Complete pattern information (~5KB)
   */
  detail_level?: "minimal" | "brief" | "full";

  /** Filter patterns by programming language */
  language?: "python" | "typescript" | "javascript";

  /** Filter patterns by category */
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

export interface MinimalPatternResult {
  /** Pattern name */
  name: string;
}

export interface BriefPatternResult extends MinimalPatternResult {
  /** Human-readable title */
  title: string;

  /** Brief description of the pattern */
  description: string;

  /** Pattern category */
  category: string;

  /** Supported languages */
  languages: string[];
}

export interface FullPatternResult extends BriefPatternResult {
  /** Common use cases for this pattern */
  use_cases: string[];

  /** Estimated token savings (e.g., "98%") */
  token_savings: string;

  /** Difficulty level */
  difficulty: "beginner" | "intermediate" | "advanced";
}

/**
 * Result type depends on detail_level parameter
 */
export type ListPatternsResult =
  | MinimalPatternResult[]
  | BriefPatternResult[]
  | FullPatternResult[];
