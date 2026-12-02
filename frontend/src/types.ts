export type SolutionStatus = "optimal" | "infeasible" | "unbounded" | "error";

export interface SolveInput {
  prices: [number, number, number];
  material_per_unit: [number, number, number];
  material_limit: number;
  min_output: [number, number, number];
}

export interface IterationStep {
  iteration: number;
  label: string;
  entering: string | null;
  leaving: string | null;
  pivot: number | null;
  mu: number | null;
  duality_gap: number | null;
  plan: number[];
  profit: number | null;
  material_used: number | null;
  material_slack: number | null;
  description: string;
}

export interface BaseSolution {
  status: SolutionStatus;
  method: "simplex" | "interior_point" | null;
  method_label: string | null;
  plan: number[] | null;
  profit: number | null;
  material_used: number | null;
  material_slack: number | null;
  shadow_price_material: number | null;
  binding_constraints: string[];
  message: string | null;
  min_material_required: number | null;
  iterations: IterationStep[];
}

export interface MethodSolution {
  simplex: BaseSolution;
  interior_point: BaseSolution;
  agree: boolean;
  note: string;
}

export interface ScenarioResult {
  id: string;
  description: string;
  status: SolutionStatus;
  plan: number[] | null;
  profit: number | null;
  material_used: number | null;
  material_slack: number | null;
  shadow_price_material: number | null;
  binding_constraints: string[];
  profit_delta: number | null;
  message: string | null;
  min_material_required: number | null;
  shadow_price_at_new_M: number | null;
  material_limit_used: number | null;
}

export interface SolveResponse {
  base: BaseSolution;
  methods: MethodSolution;
  scenarios: {
    a: ScenarioResult[];
    b: ScenarioResult[];
    c: ScenarioResult;
  };
  input: SolveInput;
  formula: {
    objective: string;
    material_constraint: string;
    min_output: string[];
    nonnegativity: string;
    note: string;
    methods?: string[];
    n_variables: number;
    n_material_constraints: number;
  };
}

export interface HistoryItem {
  id: number;
  created_at: string;
  prices: number[];
  material_per_unit: number[];
  material_limit: number;
  min_output: number[];
  status: string;
  profit: number | null;
}

export const DEFAULTS: SolveInput = {
  prices: [8, 11, 9],
  material_per_unit: [7, 9, 12],
  material_limit: 72000,
  min_output: [3000, 2000, 1000],
};

export const AUTH_STORAGE_KEY = "opr_auth_token";
export const AUTH_USER_KEY = "opr_auth_user";
