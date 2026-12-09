import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  clearAuth,
  downloadCsvFromResult,
  fetchDefaults,
  fetchHistory,
  fetchHistoryDetail,
  getSavedUsername,
  getToken,
  login as apiLogin,
  logout as apiLogout,
  saveReportToFolder,
  setAuth,
  solve,
} from "./api";
import { bindingLabel, fmt2, statusLabel } from "./format";
import {
  BaseSolution,
  DEFAULTS,
  HistoryItem,
  ScenarioResult,
  SolveInput,
  SolveResponse,
} from "./types";

type FieldErrors = Record<string, string>;

function validate(input: SolveInput): FieldErrors {
  const err: FieldErrors = {};
  for (let i = 0; i < 3; i++) {
    if (!(input.prices[i] >= 0) || Number.isNaN(input.prices[i])) {
      err[`c${i + 1}`] = `c${i + 1} должна быть ≥ 0`;
    }
    if (!(input.material_per_unit[i] > 0) || Number.isNaN(input.material_per_unit[i])) {
      err[`a${i + 1}`] = `a${i + 1} должна быть > 0`;
    }
    if (!(input.min_output[i] >= 0) || Number.isNaN(input.min_output[i])) {
      err[`P${i + 1}`] = `P${i + 1} должна быть ≥ 0`;
    }
  }
  if (!(input.material_limit >= 0) || Number.isNaN(input.material_limit)) {
    err.M = "M должна быть ≥ 0";
  }
  return err;
}

function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`status-badge status-${status}`}>{statusLabel(status)}</span>
  );
}

function plural(n: number, forms: [string, string, string]): string {
  const n10 = n % 10;
  const n100 = n % 100;
  if (n10 === 1 && n100 !== 11) return forms[0];
  if (n10 >= 2 && n10 <= 4 && (n100 < 12 || n100 > 14)) return forms[1];
  return forms[2];
}

function allScenarios(result: SolveResponse): ScenarioResult[] {
  return [...result.scenarios.a, ...result.scenarios.b, result.scenarios.c];
}

function IterationTable({ method }: { method: BaseSolution }) {
  const iterations = method.iterations ?? [];
  const [step, setStep] = useState(0);
  const lastIndex = iterations.length - 1;

  useEffect(() => {
    setStep(0);
  }, [method.method, iterations.length]);

  if (iterations.length === 0) return null;

  const isSimplex = method.method === "simplex";
  const index = Math.min(Math.max(step, 0), lastIndex);
  const it = iterations[index];
  const totalSteps = iterations[lastIndex]?.iteration ?? lastIndex;

  const go = (next: number) => setStep(Math.min(Math.max(next, 0), lastIndex));

  return (
    <div className="iteration-block">
      <h3>
        {method.method_label ?? "Метод"} — {iterations.length}{" "}
        {plural(iterations.length, ["состояние", "состояния", "состояний"])}{" "}
        (включая начальное)
      </h3>

      <div className="iteration-nav">
        <button
          type="button"
          className="btn-secondary"
          onClick={() => go(0)}
          disabled={index === 0}
          title="К начальной итерации"
        >
          ⏮ В начало
        </button>
        <button
          type="button"
          className="btn-secondary"
          onClick={() => go(index - 1)}
          disabled={index === 0}
        >
          ← Назад
        </button>
        <input
          type="range"
          min={0}
          max={lastIndex}
          step={1}
          value={index}
          onChange={(e) => go(Number(e.target.value))}
          aria-label="Номер итерации"
        />
        <span className="iteration-counter">
          Шаг {it.iteration} из {totalSteps}
        </span>
        <button
          type="button"
          className="btn-secondary"
          onClick={() => go(index + 1)}
          disabled={index === lastIndex}
        >
          Вперёд →
        </button>
        <button
          type="button"
          className="btn-secondary"
          onClick={() => go(lastIndex)}
          disabled={index === lastIndex}
          title="К последней итерации"
        >
          В конец ⏭
        </button>
      </div>

      <div className="iteration-card">
        <div className="iteration-card-head">
          <strong>Итерация {it.iteration}</strong>
          <span className="iteration-label">{it.label}</span>
        </div>
        <p className="iteration-desc">{it.description}</p>
        <dl className="iteration-metrics">
          {isSimplex ? (
            <>
              <div>
                <dt>Вводимая переменная</dt>
                <dd>{it.entering ?? "—"}</dd>
              </div>
              <div>
                <dt>Выводимая переменная</dt>
                <dd>{it.leaving ?? "—"}</dd>
              </div>
              <div>
                <dt>Ведущий элемент (пивот)</dt>
                <dd>{fmt2(it.pivot)}</dd>
              </div>
            </>
          ) : (
            <>
              <div>
                <dt>Параметр барьера μ</dt>
                <dd>{it.mu != null ? it.mu.toExponential(3) : "—"}</dd>
              </div>
              <div>
                <dt>Двойственный разрыв</dt>
                <dd>
                  {it.duality_gap != null
                    ? it.duality_gap.toExponential(3)
                    : "—"}
                </dd>
              </div>
            </>
          )}
          <div>
            <dt>x₁, шт.</dt>
            <dd>{fmt2(it.plan?.[0] ?? null)}</dd>
          </div>
          <div>
            <dt>x₂, шт.</dt>
            <dd>{fmt2(it.plan?.[1] ?? null)}</dd>
          </div>
          <div>
            <dt>x₃, шт.</dt>
            <dd>{fmt2(it.plan?.[2] ?? null)}</dd>
          </div>
          <div>
            <dt>Прибыль F, ден. ед.</dt>
            <dd>{fmt2(it.profit)}</dd>
          </div>
          <div>
            <dt>Расход материала, кг</dt>
            <dd>{fmt2(it.material_used)}</dd>
          </div>
          <div>
            <dt>Остаток материала, кг</dt>
            <dd>{fmt2(it.material_slack)}</dd>
          </div>
        </dl>
      </div>

      <details className="iteration-all">
        <summary>
          Показать все итерации таблицей ({iterations.length})
        </summary>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>№</th>
                {isSimplex ? (
                  <>
                    <th>Вводимая</th>
                    <th>Выводимая</th>
                    <th>Пивот</th>
                  </>
                ) : (
                  <>
                    <th>μ (барьер)</th>
                    <th>Двойств. разрыв</th>
                  </>
                )}
                <th>x₁, шт.</th>
                <th>x₂, шт.</th>
                <th>x₃, шт.</th>
                <th>Прибыль F, ден. ед.</th>
                <th>Расход, кг</th>
                <th>Описание</th>
              </tr>
            </thead>
            <tbody>
              {iterations.map((row, i) => (
                <tr
                  key={row.iteration}
                  className={`iteration-row${i === index ? " row-selected" : ""}`}
                  onClick={() => go(i)}
                  title="Показать эту итерацию"
                >
                  <td>{row.iteration}</td>
                  {isSimplex ? (
                    <>
                      <td>{row.entering ?? "—"}</td>
                      <td>{row.leaving ?? "—"}</td>
                      <td>{fmt2(row.pivot)}</td>
                    </>
                  ) : (
                    <>
                      <td>
                        {row.mu != null ? row.mu.toExponential(2) : "—"}
                      </td>
                      <td>
                        {row.duality_gap != null
                          ? row.duality_gap.toExponential(2)
                          : "—"}
                      </td>
                    </>
                  )}
                  <td>{fmt2(row.plan?.[0] ?? null)}</td>
                  <td>{fmt2(row.plan?.[1] ?? null)}</td>
                  <td>{fmt2(row.plan?.[2] ?? null)}</td>
                  <td>{fmt2(row.profit)}</td>
                  <td>{fmt2(row.material_used)}</td>
                  <td style={{ whiteSpace: "normal", maxWidth: 360 }}>
                    {row.description}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}

export default function App() {
  const [form, setForm] = useState<SolveInput>({ ...DEFAULTS });
  const [errors, setErrors] = useState<FieldErrors>({});
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [result, setResult] = useState<SolveResponse | null>(null);
  const [tab, setTab] = useState<"a" | "b" | "c">("a");
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("base");
  const [saveMsg, setSaveMsg] = useState<string | null>(null);

  const [username, setUsername] = useState<string | null>(getSavedUsername());
  const [token, setToken] = useState<string | null>(getToken());
  const [loginOpen, setLoginOpen] = useState(false);
  const [loginUser, setLoginUser] = useState("admin");
  const [loginPass, setLoginPass] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);

  const [historyOpen, setHistoryOpen] = useState(false);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [historyLoading, setHistoryLoading] = useState(false);

  const loggedIn = Boolean(token && username);

  useEffect(() => {
    fetchDefaults()
      .then((d) => setForm(d as SolveInput))
      .catch(() => undefined);
  }, []);

  async function refreshHistory() {
    if (!getToken()) return;
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      setHistory(await fetchHistory());
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Ошибка загрузки истории");
      if (String(err).includes("вход") || String(err).includes("401")) {
        clearAuth();
        setToken(null);
        setUsername(null);
      }
    } finally {
      setHistoryLoading(false);
    }
  }

  async function openHistory() {
    setHistoryOpen(true);
    await refreshHistory();
  }

  async function onLogin(e: FormEvent) {
    e.preventDefault();
    setLoginError(null);
    try {
      const res = await apiLogin(loginUser.trim(), loginPass);
      setAuth(res.token, res.username);
      setToken(res.token);
      setUsername(res.username);
      setLoginOpen(false);
      setLoginPass("");
    } catch (err) {
      setLoginError(err instanceof Error ? err.message : "Ошибка входа");
    }
  }

  async function onLogout() {
    await apiLogout();
    setToken(null);
    setUsername(null);
    setHistoryOpen(false);
    setHistory([]);
  }

  function setNum(
    key: "prices" | "material_per_unit" | "min_output",
    index: number,
    raw: string
  ) {
    const v = raw === "" ? NaN : Number(raw);
    setForm((prev) => {
      const next = { ...prev, [key]: [...prev[key]] as [number, number, number] };
      next[key][index] = v;
      return next;
    });
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const verr = validate(form);
    setErrors(verr);
    if (Object.keys(verr).length) {
      setApiError("Исправьте ошибки ввода");
      return;
    }
    setLoading(true);
    setApiError(null);
    setSaveMsg(null);
    try {
      const res = await solve(form);
      setResult(res);
      setSelectedScenarioId("base");
      setTab("a");
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Ошибка расчёта");
    } finally {
      setLoading(false);
    }
  }

  function resetDefaults() {
    setForm({ ...DEFAULTS });
    setErrors({});
    setApiError(null);
  }

  async function onSaveToFolder() {
    if (!result) return;
    try {
      const msg = await saveReportToFolder(result);
      setSaveMsg(msg);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        setSaveMsg("Сохранение отменено");
        return;
      }
      setSaveMsg(err instanceof Error ? err.message : "Не удалось сохранить");
    }
  }

  async function loadHistoryItem(id: number) {
    try {
      const detail = await fetchHistoryDetail(id);
      setForm(detail.input as SolveInput);
      setResult(detail.result);
      setHistoryOpen(false);
      setSelectedScenarioId("base");
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Ошибка загрузки");
    }
  }

  const comparisonRows = useMemo(() => {
    if (!result) return [];
    const rows: Array<{
      id: string;
      description: string;
      status: string;
      plan: number[] | null;
      profit: number | null;
      material_used: number | null;
      profit_delta: number | null;
      isBase?: boolean;
    }> = [
      {
        id: "base",
        description: "База (симплекс)",
        status: result.base.status,
        plan: result.base.plan,
        profit: result.base.profit,
        material_used: result.base.material_used,
        profit_delta: result.base.status === "optimal" ? 0 : null,
        isBase: true,
      },
    ];
    for (const s of allScenarios(result)) {
      rows.push({
        id: s.id,
        description: s.description,
        status: s.status,
        plan: s.plan,
        profit: s.profit,
        material_used: s.material_used,
        profit_delta: s.profit_delta,
      });
    }
    return rows;
  }, [result]);

  const profitChartData = useMemo(() => {
    return comparisonRows
      .filter((r) => r.status === "optimal" && r.profit != null)
      .map((r) => ({
        name: r.id === "base" ? "База" : r.id,
        profit: Number(r.profit!.toFixed(4)),
        delta: r.profit_delta,
        isBase: r.id === "base" || r.isBase === true,
      }));
  }, [comparisonRows]);

  const planChartData = useMemo(() => {
    if (!result) return [];
    let plan = result.base.plan;
    if (selectedScenarioId !== "base") {
      const s = allScenarios(result).find((x) => x.id === selectedScenarioId);
      if (s?.plan) plan = s.plan;
    }
    if (!plan) return [];
    return [
      { name: "x₁", value: plan[0] },
      { name: "x₂", value: plan[1] },
      { name: "x₃", value: plan[2] },
    ];
  }, [result, selectedScenarioId]);

  const scenarioList =
    result == null
      ? []
      : tab === "a"
        ? result.scenarios.a
        : tab === "b"
          ? result.scenarios.b
          : [result.scenarios.c];

  return (
    <div className="app">
      <header className="hero">
        <div className="hero-top">
          <div>
            <h1>ОПР — оптимизация производственной программы</h1>
            <p>
              Фиксированная модель: 3 вида изделий, один материал, максимизация прибыли.
              Решение двумя методами: <strong>симплекс-метод</strong> и{" "}
              <strong>метод внутренних точек</strong>. Прибыль с единицы изделия
              принимается равной оптовой цене: себестоимость в условии не задана.
            </p>
          </div>
          <div className="auth-bar">
            {loggedIn ? (
              <>
                <span className="auth-user">{username}</span>
                <button type="button" className="btn-secondary" onClick={openHistory}>
                  История расчётов
                </button>
                <button type="button" className="btn-secondary" onClick={onLogout}>
                  Выйти
                </button>
              </>
            ) : (
              <button
                type="button"
                className="btn-primary"
                onClick={() => {
                  setLoginOpen(true);
                  setLoginError(null);
                }}
              >
                Вход
              </button>
            )}
          </div>
        </div>
        <span className="note-pill">
          Методы: симплекс + внутренние точки
        </span>
      </header>

      {loginOpen && (
        <div className="modal-backdrop" onClick={() => setLoginOpen(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h2>Вход</h2>
            <p className="muted">Логин и пароль указаны в README.md</p>
            <form onSubmit={onLogin}>
              <div className="field">
                <label htmlFor="login-user">Логин</label>
                <input
                  id="login-user"
                  value={loginUser}
                  onChange={(e) => setLoginUser(e.target.value)}
                  autoComplete="username"
                />
              </div>
              <div className="field" style={{ marginTop: 10 }}>
                <label htmlFor="login-pass">Пароль</label>
                <input
                  id="login-pass"
                  type="password"
                  value={loginPass}
                  onChange={(e) => setLoginPass(e.target.value)}
                  autoComplete="current-password"
                />
              </div>
              {loginError && (
                <div className="alert alert-error" style={{ marginTop: 12 }}>
                  {loginError}
                </div>
              )}
              <div className="actions">
                <button className="btn-primary" type="submit">
                  Войти
                </button>
                <button
                  className="btn-secondary"
                  type="button"
                  onClick={() => setLoginOpen(false)}
                >
                  Отмена
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {historyOpen && (
        <div className="modal-backdrop" onClick={() => setHistoryOpen(false)}>
          <div className="modal modal-wide" onClick={(e) => e.stopPropagation()}>
            <h2>История расчётов</h2>
            {historyLoading && <p className="muted">Загрузка…</p>}
            {historyError && <div className="alert alert-error">{historyError}</div>}
            {!historyLoading && history.length === 0 && !historyError && (
              <p className="muted">Пока нет сохранённых расчётов.</p>
            )}
            <ul className="history-list">
              {history.map((h) => (
                <li key={h.id}>
                  <div>
                    <strong>#{h.id}</strong>{" "}
                    <span className="muted">
                      {new Date(h.created_at).toLocaleString("ru-RU")}
                    </span>
                    <div className="muted">
                      M={h.material_limit}; c=[{h.prices.join(", ")}]; статус:{" "}
                      {statusLabel(h.status)}; F={fmt2(h.profit)}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={() => loadHistoryItem(h.id)}
                  >
                    Открыть
                  </button>
                </li>
              ))}
            </ul>
            <div className="actions">
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setHistoryOpen(false)}
              >
                Закрыть
              </button>
            </div>
          </div>
        </div>
      )}

      <section className="panel">
        <h2>1. Ввод данных</h2>
        <form onSubmit={onSubmit}>
          <div className="form-grid">
            <div className="group-title">
              Прибыль с единицы изделия cᵢ (ден. ед.)
              <span className="group-hint">
                Численно равна оптовой цене, так как себестоимость в условии не
                задана. Это коэффициент целевой функции F = c₁x₁ + c₂x₂ + c₃x₃.
              </span>
            </div>
            {[0, 1, 2].map((i) => (
              <div className="field" key={`c${i}`}>
                <label htmlFor={`c${i}`}>c{i + 1}</label>
                <input
                  id={`c${i}`}
                  type="number"
                  step="any"
                  min={0}
                  value={Number.isNaN(form.prices[i]) ? "" : form.prices[i]}
                  onChange={(e) => setNum("prices", i, e.target.value)}
                />
                {errors[`c${i + 1}`] && (
                  <span className="field-error">{errors[`c${i + 1}`]}</span>
                )}
              </div>
            ))}

            <div className="group-title">Расход материала aᵢ (кг / ед.)</div>
            {[0, 1, 2].map((i) => (
              <div className="field" key={`a${i}`}>
                <label htmlFor={`a${i}`}>a{i + 1}</label>
                <input
                  id={`a${i}`}
                  type="number"
                  step="any"
                  min={0}
                  value={
                    Number.isNaN(form.material_per_unit[i])
                      ? ""
                      : form.material_per_unit[i]
                  }
                  onChange={(e) => setNum("material_per_unit", i, e.target.value)}
                />
                {errors[`a${i + 1}`] && (
                  <span className="field-error">{errors[`a${i + 1}`]}</span>
                )}
              </div>
            ))}

            <div className="group-title">Лимит материала</div>
            <div className="field">
              <label htmlFor="M">M (кг / месяц)</label>
              <input
                id="M"
                type="number"
                step="any"
                min={0}
                value={Number.isNaN(form.material_limit) ? "" : form.material_limit}
                onChange={(e) =>
                  setForm((p) => ({
                    ...p,
                    material_limit: e.target.value === "" ? NaN : Number(e.target.value),
                  }))
                }
              />
              {errors.M && <span className="field-error">{errors.M}</span>}
            </div>

            <div className="group-title">Месячная программа (нижняя граница) Pᵢ</div>
            {[0, 1, 2].map((i) => (
              <div className="field" key={`P${i}`}>
                <label htmlFor={`P${i}`}>P{i + 1}</label>
                <input
                  id={`P${i}`}
                  type="number"
                  step="any"
                  min={0}
                  value={Number.isNaN(form.min_output[i]) ? "" : form.min_output[i]}
                  onChange={(e) => setNum("min_output", i, e.target.value)}
                />
                {errors[`P${i + 1}`] && (
                  <span className="field-error">{errors[`P${i + 1}`]}</span>
                )}
              </div>
            ))}
          </div>

          <div className="actions">
            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? "Расчёт…" : "Рассчитать"}
            </button>
            <button className="btn-secondary" type="button" onClick={resetDefaults}>
              Сбросить к условию задачи
            </button>
          </div>
        </form>
        {apiError && (
          <div className="alert alert-error" style={{ marginTop: 14 }}>
            {apiError}
          </div>
        )}
      </section>

      {result && (
        <>
          <section className="panel">
            <h2>Математическая модель (скелет фиксирован)</h2>
            <div className="formula-box">
              {result.formula.objective}
              {"\n"}
              {result.formula.material_constraint}
              {"\n"}
              {result.formula.min_output.join("\n")}
              {"\n"}
              {result.formula.nonnegativity}
              {"\n\n"}
              {result.formula.note}
              {"\n"}
              Методы решения: {(result.formula.methods ?? []).join("; ")}
              {"\n"}
              Переменных: {result.formula.n_variables}; ограничений по материалу:{" "}
              {result.formula.n_material_constraints}
            </div>
          </section>

          <section className="panel">
            <h2>2. Сравнение методов решения</h2>
            <p className="muted">{result.methods.note}</p>
            <div className="alert alert-ok">
              Согласованность методов:{" "}
              <strong>{result.methods.agree ? "да" : "нет / расхождение"}</strong>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Метод</th>
                    <th>Статус</th>
                    <th>x₁</th>
                    <th>x₂</th>
                    <th>x₃</th>
                    <th>Прибыль F</th>
                    <th>Расход</th>
                    <th>Теневая цена</th>
                  </tr>
                </thead>
                <tbody>
                  {[result.methods.simplex, result.methods.interior_point].map((m) => (
                    <tr key={m.method ?? m.method_label ?? "m"}>
                      <td>{m.method_label}</td>
                      <td>
                        <StatusBadge status={m.status} />
                      </td>
                      <td>{fmt2(m.plan?.[0] ?? null)}</td>
                      <td>{fmt2(m.plan?.[1] ?? null)}</td>
                      <td>{fmt2(m.plan?.[2] ?? null)}</td>
                      <td>{fmt2(m.profit)}</td>
                      <td>{fmt2(m.material_used)}</td>
                      <td>{fmt2(m.shadow_price_material)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel">
            <h2>3. Пошаговый ход методов (итерации)</h2>
            <p className="muted">
              Для каждого метода показывается начальное состояние и все
              последующие итерации: текущий план, прибыль, расход материала,
              а также параметры шага алгоритма.
            </p>
            <IterationTable method={result.methods.simplex} />
            <IterationTable method={result.methods.interior_point} />
          </section>

          <section className="panel">
            <h2>4. Базовый расчёт (симплекс-метод)</h2>
            {result.base.status === "optimal" ? (
              <div className="alert alert-ok">
                Статус: <StatusBadge status={result.base.status} /> —{" "}
                {result.base.message}
              </div>
            ) : (
              <div className="alert alert-warn">
                Статус: <StatusBadge status={result.base.status} /> —{" "}
                {result.base.message}
                {result.base.min_material_required != null && (
                  <>
                    {" "}
                    Минимально нужно материала: {fmt2(result.base.min_material_required)}{" "}
                    кг.
                  </>
                )}
              </div>
            )}

            {result.base.status === "optimal" && result.base.plan && (
              <div className="kpi-grid">
                <div className="kpi">
                  <div className="label">x₁</div>
                  <div className="value">{fmt2(result.base.plan[0])}</div>
                </div>
                <div className="kpi">
                  <div className="label">x₂</div>
                  <div className="value">{fmt2(result.base.plan[1])}</div>
                </div>
                <div className="kpi">
                  <div className="label">x₃</div>
                  <div className="value">{fmt2(result.base.plan[2])}</div>
                </div>
                <div className="kpi">
                  <div className="label">Прибыль F</div>
                  <div className="value">{fmt2(result.base.profit)}</div>
                </div>
                <div className="kpi">
                  <div className="label">Расход материала</div>
                  <div className="value">{fmt2(result.base.material_used)} кг</div>
                </div>
                <div className="kpi">
                  <div className="label">Остаток (slack)</div>
                  <div className="value">{fmt2(result.base.material_slack)} кг</div>
                </div>
                <div className="kpi">
                  <div className="label">Теневая цена материала</div>
                  <div className="value">
                    {fmt2(result.base.shadow_price_material)} ден.ед./кг
                  </div>
                </div>
                <div className="kpi">
                  <div className="label">Связывающие ограничения</div>
                  <div className="value" style={{ fontSize: "0.95rem" }}>
                    {result.base.binding_constraints.map(bindingLabel).join(", ") || "—"}
                  </div>
                </div>
              </div>
            )}
          </section>

          <section className="panel">
            <h2>5. Сценарии (симплекс-метод)</h2>
            <div className="tabs">
              <button
                type="button"
                className={`tab ${tab === "a" ? "active" : ""}`}
                onClick={() => setTab("a")}
              >
                Сценарий а (±10% к P)
              </button>
              <button
                type="button"
                className={`tab ${tab === "b" ? "active" : ""}`}
                onClick={() => setTab("b")}
              >
                Сценарий б (±10% к прибыли cᵢ)
              </button>
              <button
                type="button"
                className={`tab ${tab === "c" ? "active" : ""}`}
                onClick={() => setTab("c")}
              >
                Сценарий в (M +10%)
              </button>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Описание</th>
                    <th>Статус</th>
                    <th>x₁</th>
                    <th>x₂</th>
                    <th>x₃</th>
                    <th>Прибыль</th>
                    <th>Расход</th>
                    <th>Δ прибыли</th>
                  </tr>
                </thead>
                <tbody>
                  {scenarioList.map((s) => (
                    <tr
                      key={s.id}
                      className={s.status !== "optimal" ? "row-bad" : undefined}
                    >
                      <td>{s.id}</td>
                      <td style={{ whiteSpace: "normal", maxWidth: 320 }}>
                        {s.description}
                        {s.id === "c_M_up" && s.shadow_price_at_new_M != null && (
                          <div className="muted">
                            Теневая цена материала при M&apos; ={" "}
                            {fmt2(s.shadow_price_at_new_M)} ден.ед./кг
                            {s.material_limit_used != null &&
                              ` (M' = ${fmt2(s.material_limit_used)} кг)`}
                          </div>
                        )}
                        {s.status !== "optimal" && s.message && (
                          <div className="muted">{s.message}</div>
                        )}
                      </td>
                      <td>
                        <StatusBadge status={s.status} />
                      </td>
                      <td>{fmt2(s.plan?.[0] ?? null)}</td>
                      <td>{fmt2(s.plan?.[1] ?? null)}</td>
                      <td>{fmt2(s.plan?.[2] ?? null)}</td>
                      <td>{fmt2(s.profit)}</td>
                      <td>{fmt2(s.material_used)}</td>
                      <td>{fmt2(s.profit_delta)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel">
            <h2>6. Сравнение: база vs сценарии</h2>
            <div className="actions" style={{ marginTop: 0, marginBottom: 12 }}>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => downloadCsvFromResult(result)}
              >
                Экспорт CSV
              </button>
              <button type="button" className="btn-primary" onClick={onSaveToFolder}>
                Сохранить в папку…
              </button>
            </div>
            {saveMsg && <div className="alert alert-ok">{saveMsg}</div>}
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Сценарий</th>
                    <th>Описание</th>
                    <th>x₁</th>
                    <th>x₂</th>
                    <th>x₃</th>
                    <th>Прибыль</th>
                    <th>Расход</th>
                    <th>Δ прибыли</th>
                    <th>Статус</th>
                  </tr>
                </thead>
                <tbody>
                  {comparisonRows.map((r) => (
                    <tr
                      key={r.id}
                      className={
                        r.isBase
                          ? "row-base"
                          : r.status !== "optimal"
                            ? "row-bad"
                            : undefined
                      }
                    >
                      <td>{r.id}</td>
                      <td style={{ whiteSpace: "normal", maxWidth: 280 }}>
                        {r.description}
                      </td>
                      <td>{fmt2(r.plan?.[0] ?? null)}</td>
                      <td>{fmt2(r.plan?.[1] ?? null)}</td>
                      <td>{fmt2(r.plan?.[2] ?? null)}</td>
                      <td>{fmt2(r.profit)}</td>
                      <td>{fmt2(r.material_used)}</td>
                      <td>{fmt2(r.profit_delta)}</td>
                      <td>
                        <StatusBadge status={r.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel">
            <h2>7. Визуализация</h2>
            <div className="charts">
              <div className="chart-box chart-box-wide">
                <h3>Прибыль по сценариям, ден. ед.</h3>
                <p className="chart-note">
                  Горизонтальные столбцы: прибыль F, ден. ед., с точностью до
                  двух знаков после запятой. Базовый расчёт выделен цветом;
                  точное значение указано у каждого столбца.
                </p>
                <ResponsiveContainer width="100%" height={540}>
                  <BarChart
                    layout="vertical"
                    data={profitChartData}
                    margin={{ top: 4, right: 104, left: 8, bottom: 34 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                    <XAxis
                      type="number"
                      tickFormatter={(v: number) => fmt2(v)}
                      label={{
                        value: "Прибыль, ден. ед.",
                        position: "insideBottom",
                        offset: -20,
                        fontSize: 11,
                      }}
                    />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={132}
                      interval={0}
                      tick={{ fontSize: 10 }}
                    />
                    <Tooltip
                      formatter={(v: number) => [`${fmt2(v)} ден. ед.`, "Прибыль"]}
                    />
                    <Bar dataKey="profit" name="Прибыль, ден. ед.">
                      <LabelList
                        dataKey="profit"
                        position="right"
                        formatter={(v: number) => fmt2(v)}
                        style={{ fontSize: 10, fill: "#24505a" }}
                      />
                      {profitChartData.map((d) => (
                        <Cell
                          key={d.name}
                          fill={d.isBase ? "#b45309" : "#0d6e6e"}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="chart-box">
                <h3>План x₁ / x₂ / x₃</h3>
                <div className="select-row">
                  <label htmlFor="scen-select">Сценарий:</label>
                  <select
                    id="scen-select"
                    value={selectedScenarioId}
                    onChange={(e) => setSelectedScenarioId(e.target.value)}
                  >
                    <option value="base">База</option>
                    {allScenarios(result).map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.id} — {s.description.slice(0, 60)}
                      </option>
                    ))}
                  </select>
                </div>
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart
                    data={planChartData}
                    margin={{ top: 24, right: 16, left: 8, bottom: 24 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis
                      label={{
                        value: "Объём выпуска, шт.",
                        angle: -90,
                        position: "insideLeft",
                        fontSize: 11,
                      }}
                    />
                    <Tooltip
                      formatter={(v: number) => [`${fmt2(v)} шт.`, "Объём"]}
                    />
                    <Bar dataKey="value" name="Объём, шт." fill="#2a6f97">
                      <LabelList
                        dataKey="value"
                        position="top"
                        formatter={(v: number) => fmt2(v)}
                        style={{ fontSize: 10, fill: "#24505a" }}
                      />
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
