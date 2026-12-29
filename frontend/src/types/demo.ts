export interface DemoStatus {
  is_demo_environment: boolean;
  ai_enabled: boolean;
  ai_model: string;
  demo_seed: number;
  counts: Record<string, number>;
  is_empty: boolean;
}

export interface DemoActionResult {
  action: string;
  success: boolean;
  message: string;
  counts: Record<string, number>;
  issues: string[];
  elapsed_seconds: number;
}

export interface ScenarioInfo {
  key: string;
  label_ar: string;
}

export interface ScenarioResult {
  scenario_key: string;
  label_ar: string;
  result: Record<string, unknown>;
}
