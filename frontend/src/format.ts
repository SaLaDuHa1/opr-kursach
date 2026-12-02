export function fmt2(v: number | null | undefined): string {
  if (v == null || Number.isNaN(v)) return "—";
  return v.toLocaleString("ru-RU", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export function statusLabel(status: string): string {
  switch (status) {
    case "optimal":
      return "оптимально";
    case "infeasible":
      return "несовместно";
    case "unbounded":
      return "неограничено";
    case "error":
      return "ошибка";
    default:
      return status;
  }
}

export function bindingLabel(code: string): string {
  switch (code) {
    case "material":
      return "материал";
    case "min_x1":
      return "мин. x₁";
    case "min_x2":
      return "мин. x₂";
    case "min_x3":
      return "мин. x₃";
    default:
      return code;
  }
}
