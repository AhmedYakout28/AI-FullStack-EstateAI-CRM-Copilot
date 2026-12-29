export interface CopilotQueryResponse {
  tool_used: string | null;
  structured_result: Record<string, unknown>;
  explanation: string;
  ai_enabled: boolean;
  latency_ms: number;
}
