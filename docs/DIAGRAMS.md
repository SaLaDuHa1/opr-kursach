# UML- и ER-диаграммы проекта «ОПР — оптимизация производственной программы»

Документ описывает архитектуру **текущей реализации**: FastAPI + SQLite + React, один пользователь (`admin`), два метода решения (симплекс и метод внутренних точек).

> Диаграммы в формате **Mermaid** — их можно просмотреть в VS Code/Cursor (Preview), на GitHub или на [mermaid.live](https://mermaid.live).

---

## 1. Концептуальная модель базы данных

Концептуальный уровень отражает **предметную область**, а не физическое хранение. Пользователь в системе один; учётная запись проверяется в памяти сервера и **не сохраняется в SQLite**. В БД персистентно хранится только **история расчётов**.

```mermaid
erDiagram
    ПОЛЬЗОВАТЕЛЬ ||--o{ РАСЧЁТ : "выполняет"
    РАСЧЁТ ||--|| ВХОДНЫЕ_ДАННЫЕ : "содержит"
    РАСЧЁТ ||--|| РЕЗУЛЬТАТ : "имеет"

    ПОЛЬЗОВАТЕЛЬ {
        string логин "admin (константа, не в БД)"
        string пароль "проверка в памяти"
        string токен_сессии "Bearer, в памяти сервера"
    }

    РАСЧЁТ {
        int идентификатор PK
        datetime дата_время "UTC"
        string статус "optimal | infeasible | unbounded | error"
        float прибыль "F, nullable"
    }

    ВХОДНЫЕ_ДАННЫЕ {
        float цены "c1, c2, c3"
        float нормы_расхода "a1, a2, a3"
        float лимит_материала "M"
        float мин_программа "P1, P2, P3"
    }

    РЕЗУЛЬТАТ {
        json базовое_решение "симплекс"
        json оба_метода "simplex + interior_point"
        json сценарии "a, b, c"
        json формула_задачи
    }
```

**Пояснения:**

| Сущность | Описание |
|----------|----------|
| **Пользователь** | Единственный зарегистрированный пользователь; авторизация не персистентна |
| **Расчёт** | Один запуск решения ЛП-задачи с фиксированным скелетом (3 изделия, 1 материал) |
| **Входные данные** | Числовые параметры c, a, M, P — единственное, что пользователь может менять |
| **Результат** | Полный ответ API: база, сравнение методов, сценарии, формула |

---

## 2. Физическая модель базы данных

Физически используется **SQLite** (`backend/data/history.db`), ORM **SQLAlchemy**. Одна таблица `calculation_history`.

```mermaid
erDiagram
    calculation_history {
        INTEGER id PK "AUTOINCREMENT"
        DATETIME created_at "NOT NULL, INDEX, timezone=True"
        TEXT prices_json "NOT NULL, JSON-массив [c1,c2,c3]"
        TEXT material_per_unit_json "NOT NULL, JSON-массив [a1,a2,a3]"
        REAL material_limit "NOT NULL, M"
        TEXT min_output_json "NOT NULL, JSON-массив [P1,P2,P3]"
        VARCHAR_32 status "NOT NULL"
        REAL profit "NULL"
        TEXT result_json "NOT NULL, полный SolveResponse"
    }
```

### DDL (логический эквивалент)

```sql
CREATE TABLE calculation_history (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at              DATETIME NOT NULL,
    prices_json             TEXT NOT NULL,
    material_per_unit_json  TEXT NOT NULL,
    material_limit          REAL NOT NULL,
    min_output_json         TEXT NOT NULL,
    status                  VARCHAR(32) NOT NULL,
    profit                  REAL,
    result_json             TEXT NOT NULL
);

CREATE INDEX ix_calculation_history_created_at
    ON calculation_history (created_at);
```

### Денормализация

| Поле | Зачем дублируется |
|------|-------------------|
| `prices_json`, `material_per_unit_json`, `min_output_json`, `material_limit` | Быстрый список истории без разбора `result_json` |
| `status`, `profit` | Отображение в таблице истории |
| `result_json` | Полное восстановление расчёта (методы, сценарии, графики) |

**Токены авторизации** хранятся в `_active_tokens: set[str]` (Python, RAM), не в БД.

---

## 3. Диаграмма Use Case

```mermaid
flowchart TB
    subgraph actors [Акторы]
        U((Пользователь<br/>admin))
    end

    subgraph system [Система «ОПР — оптимизация программы»]
        UC1[Войти в систему]
        UC2[Выйти из системы]
        UC3[Просмотреть значения по умолчанию]
        UC4[Ввести числовые параметры задачи]
        UC5[Рассчитать оптимальный план]
        UC6[Сравнить симплекс и метод внутренних точек]
        UC7[Просмотреть сценарии a / b / c]
        UC8[Просмотреть таблицу сравнения и графики]
        UC9[Экспортировать CSV]
        UC10[Сохранить отчёт в выбранную папку]
        UC11[Просмотреть историю расчётов]
        UC12[Открыть расчёт из истории]
        UC13[Экспортировать CSV из истории]
    end

    U --> UC1
    U --> UC2
    U --> UC3
    U --> UC4
    U --> UC5
    U --> UC6
    U --> UC7
    U --> UC8
    U --> UC9
    U --> UC10
    U --> UC11
    U --> UC12
    U --> UC13

    UC5 -.->|include| UC6
    UC5 -.->|include| UC7
    UC5 -.->|extend| UC9
    UC5 -.->|extend| UC10
    UC11 -.->|include| UC12
    UC11 -.->|extend| UC13

    UC11 -.->|требует| UC1
    UC12 -.->|требует| UC1
    UC13 -.->|требует| UC1
    UC2 -.->|требует| UC1
```

### Матрица доступа

| Use Case | Без входа | После входа |
|----------|-----------|-------------|
| Рассчитать, сценарии, графики, CSV, сохранение в папку | ✓ | ✓ |
| История расчётов, открыть из истории, CSV из истории | ✗ | ✓ |

---

## 4. Диаграмма StateChart

### 4.1. Диаграмма Sequence

```mermaid
stateDiagram-v2
    [*] --> Гость : открыть приложение

    Гость --> Форма_входа : нажать «Вход»
    Форма_входа --> Гость : отмена / неверный пароль
    Форма_входа --> Авторизован : POST /api/login OK

    Авторизован --> Гость : «Выйти» / POST /api/logout
    Авторизован --> Гость : токен недействителен (401)

    state Авторизован {
        [*] --> Главная
        Главная --> Модалка_истории : «История расчётов»
        Модалка_истории --> Главная : закрыть / открыть расчёт
    }

    note right of Гость
        Расчёт и экспорт доступны
    end note
    note right of Авторизован
        + история по кнопке
    end note
```

### 4.2. Жизненный цикл одного расчёта (backend)

```mermaid
stateDiagram-v2
    [*] --> Приём_запроса : POST /api/solve

    Приём_запроса --> Валидация : Pydantic SolveRequest

    Валидация --> Отклонён : ошибки c, a, P, M
    Отклонён --> [*] : HTTP 422

    Валидация --> Проверка_совместимости : sum(a_i·P_i) vs M

    Проверка_совместимости --> Несовместен : sum(a_i·P_i) > M
    Несовместен --> Сохранение : status=infeasible

    Проверка_совместимости --> Решение_симплекс : OK
    Решение_симплекс --> Решение_ВТ : parallel
    Решение_ВТ --> Сравнение_методов

    Решение_симплекс --> Несовместен : infeasible
    Решение_симплекс --> Неограничен : unbounded
    Решение_симплекс --> Ошибка : error

    Сравнение_методов --> Сценарии : run_scenarios (симплекс)
    Сценарии --> Сохранение : INSERT calculation_history

    Сохранение --> Оптимален : status=optimal
    Сохранение --> Несовместен
    Сохранение --> Неограничен
    Сохранение --> Ошибка

    Оптимален --> [*] : SolveResponse 200
    Несовместен --> [*]
    Неограничен --> [*]
    Ошибка --> [*]
```

---

## 5. Диаграмма Sequence

### 5.1. Расчёт задачи (POST /api/solve)

```mermaid
sequenceDiagram
    autonumber
    actor U as Пользователь
    participant FE as Frontend (React)
    participant API as FastAPI (main.py)
    participant SCH as schemas.py
    participant SCN as scenarios.py
    participant SOL as solver.py
    participant DB as SQLite

    U->>FE: Ввод c, a, M, P → «Рассчитать»
    FE->>FE: validate(form)
    FE->>API: POST /api/solve {prices, material_per_unit, material_limit, min_output}

    API->>SCH: SolveRequest (Pydantic)
    alt ошибка валидации
        SCH-->>API: ValidationError
        API-->>FE: 422 + сообщение на русском
        FE-->>U: показать ошибку
    end

    API->>SCN: solve_with_scenarios(req)

    SCN->>SOL: solve_both_methods(req)
    SOL->>SOL: solve_problem(method=simplex)
    SOL->>SOL: _solve_simplex()
    SOL->>SOL: solve_problem(method=interior_point)
    SOL->>SOL: _solve_interior_point() / linprog highs-ipm
    SOL-->>SCN: base (simplex), MethodSolution

    loop сценарии a, b, c (×17)
        SCN->>SOL: solve_problem(req', simplex)
        SOL-->>SCN: BaseSolution
    end

    SCN-->>API: base, methods, scenarios
    API->>SOL: build_formula(req)
    SOL-->>API: formula dict

    API->>DB: INSERT calculation_history
    DB-->>API: id, created_at

    API-->>FE: SolveResponse JSON
    FE->>FE: отрисовка методов, KPI, сценариев, графиков
    FE-->>U: результат на экране
```

### 5.2. Вход и просмотр истории

```mermaid
sequenceDiagram
    autonumber
    actor U as Пользователь
    participant FE as Frontend
    participant API as FastAPI
    participant AUTH as auth.py
    participant DB as SQLite

    U->>FE: «Вход» → admin / opr2026
    FE->>API: POST /api/login {username, password}
    API->>AUTH: verify_credentials()
    alt неверный пароль
        AUTH-->>API: false
        API-->>FE: 401
    else OK
        AUTH->>AUTH: issue_token() → _active_tokens
        API-->>FE: {token, username}
        FE->>FE: localStorage token
    end

    U->>FE: «История расчётов»
    FE->>API: GET /api/history<br/>Authorization: Bearer token
    API->>AUTH: require_user()
    AUTH-->>API: token valid
    API->>DB: SELECT ... ORDER BY created_at DESC
    DB-->>API: rows
    API-->>FE: HistoryItem[]
    FE-->>U: модальное окно списка

    U->>FE: «Открыть» расчёт #id
    FE->>API: GET /api/history/{id} + Bearer
    API->>DB: SELECT result_json
    DB-->>API: SolveResponse
    API-->>FE: HistoryDetail
    FE->>FE: setForm + setResult
    FE-->>U: восстановленный расчёт
```

---

## 6. Диаграмма классов

Диаграмма отражает **основные классы backend** (слой API, домен, персистентность) и ключевые типы frontend.

```mermaid
classDiagram
    direction TB

    class FastAPIApp {
        +on_startup()
        +login(LoginRequest) LoginResponse
        +logout() dict
        +get_defaults() DefaultsResponse
        +solve(SolveRequest) SolveResponse
        +history_list() List~HistoryItem~
        +history_detail(id) HistoryDetail
        +export_csv() StreamingResponse
    }

    class AuthModule {
        +AUTH_USERNAME: str
        +AUTH_PASSWORD: str
        -_active_tokens: Set~str~
        +verify_credentials(u, p) bool
        +issue_token() str
        +revoke_token(token)
        +require_user() str
    }

    class SolveRequest {
        +prices: List~float~
        +material_per_unit: List~float~
        +material_limit: float
        +min_output: List~float~
        +validate()
    }

    class BaseSolution {
        +status: SolutionStatus
        +method: SolverMethodName
        +method_label: str
        +plan: List~float~
        +profit: float
        +material_used: float
        +material_slack: float
        +shadow_price_material: float
        +binding_constraints: List~str~
    }

    class MethodSolution {
        +simplex: BaseSolution
        +interior_point: BaseSolution
        +agree: bool
        +note: str
    }

    class ScenariosBundle {
        +a: List~ScenarioResult~
        +b: List~ScenarioResult~
        +c: ScenarioResult
    }

    class SolveResponse {
        +base: BaseSolution
        +methods: MethodSolution
        +scenarios: ScenariosBundle
        +input: SolveRequest
        +formula: dict
    }

    class SolverModule {
        +solve_problem(req, method) BaseSolution
        +solve_both_methods(req) Tuple
        +build_formula(req) dict
        -_solve_simplex(c, a, M, P)
        -_solve_interior_point(c, a, M, P)
        -_shadow_price_material(...)
    }

    class ScenariosModule {
        +solve_with_scenarios(req) Tuple
        +run_scenarios(req, base) ScenariosBundle
        -_with_overrides(...)
        -_to_scenario(...)
    }

    class CalculationHistory {
        +id: int
        +created_at: datetime
        +prices_json: str
        +material_per_unit_json: str
        +material_limit: float
        +min_output_json: str
        +status: str
        +profit: float
        +result_json: str
    }

    class Database {
        +engine: Engine
        +SessionLocal: sessionmaker
        +init_db()
        +get_db() Session
    }

    class ReactApp {
        -form: SolveInput
        -result: SolveResponse
        -token: string
        +onSubmit()
        +openHistory()
        +saveReportToFolder()
    }

    class ApiClient {
        +login()
        +logout()
        +solve()
        +fetchHistory()
        +saveReportToFolder()
    }

    FastAPIApp --> AuthModule : uses
    FastAPIApp --> ScenariosModule : uses
    FastAPIApp --> Database : uses
    FastAPIApp ..> SolveRequest : accepts
    FastAPIApp ..> SolveResponse : returns

    ScenariosModule --> SolverModule : uses
    ScenariosModule ..> ScenariosBundle : creates
    ScenariosModule ..> MethodSolution : creates

    SolverModule ..> BaseSolution : creates
    SolverModule ..> SolveRequest : reads

    Database --> CalculationHistory : maps

    ReactApp --> ApiClient : uses
    ApiClient ..> SolveRequest : sends
    ApiClient ..> SolveResponse : receives
```

### Компоненты frontend (логический уровень)

```mermaid
classDiagram
    direction LR

    class App {
        форма ввода
        блок методов
        сценарии a/b/c
        графики Recharts
        модалки вход/история
    }

    class types_ts {
        SolveInput
        SolveResponse
        BaseSolution
        MethodSolution
    }

    class api_ts {
        login logout solve
        fetchHistory saveReportToFolder
    }

    class format_ts {
        fmt2 statusLabel bindingLabel
    }

    App --> api_ts
    App --> types_ts
    App --> format_ts
```

---

## 7. Диаграмма развёртывания (дополнительно)

```mermaid
flowchart LR
    subgraph client [Клиент]
        Browser[Браузер<br/>localhost:5173]
    end

    subgraph frontend [Frontend]
        Vite[Vite Dev Server]
        React[React + TypeScript]
    end

    subgraph backend [Backend]
        Uvicorn[Uvicorn :8000]
        FastAPI[FastAPI app]
        Solver[SciPy / симплекс]
        AuthRAM[Токены в RAM]
    end

    subgraph storage [Хранение]
        SQLite[(history.db)]
    end

    Browser --> Vite
    Vite --> React
    React -->|/api proxy| Uvicorn
    Uvicorn --> FastAPI
    FastAPI --> Solver
    FastAPI --> AuthRAM
    FastAPI --> SQLite
```

---

## Связь диаграмм с файлами проекта

| Диаграмма | Основные файлы |
|-----------|----------------|
| Концептуальная / физическая БД | `backend/app/models.py`, `backend/app/db.py` |
| Use Case | `frontend/src/App.tsx`, `backend/app/main.py` |
| StateChart (сессия) | `frontend/src/App.tsx`, `backend/app/auth.py` |
| StateChart (расчёт) | `backend/app/solver.py`, `backend/app/scenarios.py` |
| Sequence | `backend/app/main.py`, `frontend/src/api.ts` |
| Class | `backend/app/*.py`, `frontend/src/*` |

---

## Экспорт в изображения

1. Скопируйте блок ` ```mermaid ... ``` ` на https://mermaid.live  
2. Экспортируйте PNG/SVG для отчёта или презентации  
3. Для PlantUML/Draw.io — используйте эту документацию как спецификацию
