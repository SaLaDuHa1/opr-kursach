import type { HistoryItem, SolveInput, SolveResponse } from "./types";
import { AUTH_STORAGE_KEY, AUTH_USER_KEY } from "./types";

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) {
      return data.detail
        .map((d: { loc?: string[]; msg?: string }) => {
          const field = d.loc?.slice(-1)[0] ?? "";
          return field ? `${field}: ${d.msg}` : d.msg ?? "Ошибка валидации";
        })
        .join("; ");
    }
    return JSON.stringify(data);
  } catch {
    return res.statusText || "Неизвестная ошибка";
  }
}

export function getToken(): string | null {
  return localStorage.getItem(AUTH_STORAGE_KEY);
}

export function getSavedUsername(): string | null {
  return localStorage.getItem(AUTH_USER_KEY);
}

export function setAuth(token: string, username: string) {
  localStorage.setItem(AUTH_STORAGE_KEY, token);
  localStorage.setItem(AUTH_USER_KEY, username);
}

export function clearAuth() {
  localStorage.removeItem(AUTH_STORAGE_KEY);
  localStorage.removeItem(AUTH_USER_KEY);
}

function authHeaders(): HeadersInit {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function login(username: string, password: string): Promise<{ token: string; username: string }> {
  const res = await fetch("/api/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function logout(): Promise<void> {
  const token = getToken();
  if (!token) return;
  try {
    await fetch("/api/logout", {
      method: "POST",
      headers: { ...authHeaders() },
    });
  } finally {
    clearAuth();
  }
}

export async function fetchDefaults(): Promise<SolveInput> {
  const res = await fetch("/api/defaults");
  if (!res.ok) throw new Error(await parseError(res));
  const data = await res.json();
  return {
    prices: data.prices,
    material_per_unit: data.material_per_unit,
    material_limit: data.material_limit,
    min_output: data.min_output,
  };
}

export async function solve(input: SolveInput): Promise<SolveResponse> {
  const res = await fetch("/api/solve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchHistory(limit = 30): Promise<HistoryItem[]> {
  const res = await fetch(`/api/history?limit=${limit}`, {
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchHistoryDetail(id: number): Promise<{
  id: number;
  created_at: string;
  input: SolveInput;
  result: SolveResponse;
}> {
  const res = await fetch(`/api/history/${id}`, {
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

function buildCsvContent(result: SolveResponse): string {
  const sep = ";";
  const header = [
    "scenario",
    "description",
    "status",
    "method",
    "x1",
    "x2",
    "x3",
    "profit",
    "material_used",
    "material_slack",
    "shadow_price_material",
    "profit_delta",
    "binding_constraints",
    "message",
  ];

  const lines: string[][] = [header];

  const push = (
    name: string,
    description: string,
    status: string,
    method: string,
    plan: number[] | null,
    profit: number | null,
    used: number | null,
    slack: number | null,
    shadow: number | null,
    delta: number | null,
    binding: string[],
    message: string | null
  ) => {
    const p = plan ?? [null, null, null];
    lines.push([
      name,
      description,
      status,
      method,
      p[0] == null ? "" : String(p[0]),
      p[1] == null ? "" : String(p[1]),
      p[2] == null ? "" : String(p[2]),
      profit == null ? "" : String(profit),
      used == null ? "" : String(used),
      slack == null ? "" : String(slack),
      shadow == null ? "" : String(shadow),
      delta == null ? "" : String(delta),
      binding.join("|"),
      message ?? "",
    ]);
  };

  push(
    "method_simplex",
    result.methods.simplex.method_label ?? "Симплекс-метод",
    result.methods.simplex.status,
    "simplex",
    result.methods.simplex.plan,
    result.methods.simplex.profit,
    result.methods.simplex.material_used,
    result.methods.simplex.material_slack,
    result.methods.simplex.shadow_price_material,
    0,
    result.methods.simplex.binding_constraints,
    result.methods.simplex.message
  );
  push(
    "method_interior_point",
    result.methods.interior_point.method_label ?? "Метод внутренних точек",
    result.methods.interior_point.status,
    "interior_point",
    result.methods.interior_point.plan,
    result.methods.interior_point.profit,
    result.methods.interior_point.material_used,
    result.methods.interior_point.material_slack,
    result.methods.interior_point.shadow_price_material,
    0,
    result.methods.interior_point.binding_constraints,
    result.methods.interior_point.message
  );

  const b = result.base;
  push(
    "base",
    "Базовый расчёт",
    b.status,
    b.method ?? "simplex",
    b.plan,
    b.profit,
    b.material_used,
    b.material_slack,
    b.shadow_price_material,
    b.status === "optimal" ? 0 : null,
    b.binding_constraints,
    b.message
  );

  for (const s of [...result.scenarios.a, ...result.scenarios.b, result.scenarios.c]) {
    push(
      s.id,
      s.description,
      s.status,
      "simplex",
      s.plan,
      s.profit,
      s.material_used,
      s.material_slack,
      s.shadow_price_at_new_M ?? s.shadow_price_material,
      s.profit_delta,
      s.binding_constraints,
      s.message
    );
  }

  return (
    "\uFEFF" +
    lines
      .map((row) => row.map((cell) => `"${String(cell).replace(/"/g, '""')}"`).join(sep))
      .join("\n")
  );
}

function buildReportText(result: SolveResponse): string {
  const lines: string[] = [];
  const appendIterations = (
    label: string,
    method: typeof result.methods.simplex
  ) => {
    const items = method.iterations ?? [];
    lines.push(`--- Итерации: ${label} (${items.length}) ---`);
    for (const it of items) {
      const extra =
        it.pivot != null
          ? `вводимая=${it.entering ?? "—"}, выводимая=${it.leaving ?? "—"}, пивот=${it.pivot}`
          : `μ=${it.mu ?? "—"}, двойств. разрыв=${it.duality_gap ?? "—"}`;
      lines.push(
        `${it.iteration}: ${it.label}; ${extra}; x=(${it.plan.join("; ")}); ` +
          `F=${it.profit ?? "—"}; расход=${it.material_used ?? "—"}; ${it.description}`
      );
    }
    lines.push("");
  };
  lines.push("ОТЧЁТ: оптимизация производственной программы");
  lines.push("=".repeat(60));
  lines.push(`Методы: ${(result.formula.methods ?? []).join("; ")}`);
  lines.push(result.formula.objective);
  lines.push(result.formula.material_constraint);
  lines.push(...result.formula.min_output);
  lines.push("");
  lines.push("--- Симплекс-метод ---");
  const sx = result.methods.simplex;
  lines.push(`Статус: ${sx.status}`);
  if (sx.plan) lines.push(`План: x1=${sx.plan[0]}, x2=${sx.plan[1]}, x3=${sx.plan[2]}`);
  if (sx.profit != null) lines.push(`Прибыль F: ${sx.profit}`);
  if (sx.shadow_price_material != null) {
    lines.push(`Теневая цена материала: ${sx.shadow_price_material}`);
  }
  appendIterations("Симплекс-метод", sx);
  lines.push("--- Метод внутренних точек ---");
  const ip = result.methods.interior_point;
  lines.push(`Статус: ${ip.status}`);
  if (ip.plan) lines.push(`План: x1=${ip.plan[0]}, x2=${ip.plan[1]}, x3=${ip.plan[2]}`);
  if (ip.profit != null) lines.push(`Прибыль F: ${ip.profit}`);
  appendIterations("Метод внутренних точек", ip);
  lines.push(`Методы согласованы: ${result.methods.agree ? "да" : "нет"}`);
  lines.push("");
  lines.push("--- Сценарии (симплекс) ---");
  for (const s of [...result.scenarios.a, ...result.scenarios.b, result.scenarios.c]) {
    lines.push(
      `${s.id}: ${s.status}; F=${s.profit ?? "—"}; ΔF=${s.profit_delta ?? "—"}; ${s.description}`
    );
  }
  return lines.join("\n");
}

/** Сохранение отчёта в выбранную пользователем папку (File System Access API). */
export async function saveReportToFolder(result: SolveResponse): Promise<string> {
  const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  const csvName = `opr_report_${stamp}.csv`;
  const txtName = `opr_report_${stamp}.txt`;
  const csv = buildCsvContent(result);
  const txt = buildReportText(result);

  // Chromium: выбор папки
  const w = window as Window & {
    showDirectoryPicker?: () => Promise<FileSystemDirectoryHandle>;
  };

  if (typeof w.showDirectoryPicker === "function") {
    const dir = await w.showDirectoryPicker();
    const csvHandle = await dir.getFileHandle(csvName, { create: true });
    const csvWritable = await csvHandle.createWritable();
    await csvWritable.write(csv);
    await csvWritable.close();

    const txtHandle = await dir.getFileHandle(txtName, { create: true });
    const txtWritable = await txtHandle.createWritable();
    await txtWritable.write(txt);
    await txtWritable.close();
    return `Сохранено в выбранную папку: ${csvName}, ${txtName}`;
  }

  // Fallback: диалог сохранения файла
  const sw = window as Window & {
    showSaveFilePicker?: (opts?: {
      suggestedName?: string;
      types?: Array<{ description: string; accept: Record<string, string[]> }>;
    }) => Promise<FileSystemFileHandle>;
  };

  if (typeof sw.showSaveFilePicker === "function") {
    const handle = await sw.showSaveFilePicker({
      suggestedName: csvName,
      types: [
        {
          description: "CSV",
          accept: { "text/csv": [".csv"] },
        },
      ],
    });
    const writable = await handle.createWritable();
    await writable.write(csv);
    await writable.close();
    return `Файл сохранён: ${csvName}`;
  }

  // Старый fallback: скачивание через браузер
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = csvName;
  a.click();
  URL.revokeObjectURL(url);
  return `Браузер не поддерживает выбор папки — файл скачан: ${csvName}`;
}

export function downloadCsvFromResult(result: SolveResponse, filename = "calculation.csv") {
  const csv = buildCsvContent(result);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
