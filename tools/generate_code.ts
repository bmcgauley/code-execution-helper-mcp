/**
 * Generate executable code for calling an MCP tool
 *
 * Creates type-safe, production-ready code with proper error handling
 * and resource access patterns.
 *
 * @category code_generation
 */
export interface GenerateCodeParams {
  /**
   * Name of the MCP tool to generate code for
   *
   * Examples:
   * - "webscrape_scrape_url"
   * - "midi_text_to_midi"
   * - "code_helper_list_patterns"
   */
  tool_name: string;

  /**
   * Target programming language
   */
  language: "python" | "typescript" | "javascript";

  /**
   * Tool parameters to include in generated code
   *
   * Example for webscrape_scrape_url:
   * {
   *   "url": "https://example.com",
   *   "response_format": "markdown"
   * }
   */
  parameters?: Record<string, any>;

  /**
   * Include try/catch error handling with retries
   * Default: true
   */
  include_error_handling?: boolean;

  /**
   * Include resource fetching pattern (if tool returns resources)
   * Default: true
   */
  include_resource_access?: boolean;

  /**
   * Include explanatory comments in generated code
   * Default: true
   */
  include_comments?: boolean;
}

export interface GenerateCodeResult {
  /** Generated code as a string */
  code: string;

  /** Target language */
  language: string;

  /** Tool name that was generated */
  tool_name: string;

  /** Features included in generated code */
  includes: {
    error_handling: boolean;
    resource_access: boolean;
    comments: boolean;
  };
}
