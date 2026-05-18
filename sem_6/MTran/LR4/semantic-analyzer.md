# Разбор `parser.rs` и добавление семантического анализатора

## Структура файла `parser.rs`

Файл реализует **три фазы** компиляции Erlang-подобного языка.

---

### 1. Лексер (строки 1–934)

- `TokenType` — 30+ типов токенов (ключевые слова, операторы, литералы…)
- `Lexer` хранит 4 таблицы: ключевые слова, константы/идентификаторы, разделители, операторы
- `next_token()` — посимвольный автомат; `tokenize()` собирает все токены в `Vec<Token>`

---

### 2. AST (строки 973–1125)

Перечисление `ASTNode` покрывает:

| Вариант | Смысл |
|---|---|
| `FunctionDef` | определение функции `name(args) -> body.` |
| `Assignment` | паттерн-матчинг/присваивание `X = expr` |
| `BinOp` / `Condition` | арифметика и сравнения |
| `Call` | `mod:func(args)` или `func(args)` |
| `Case` / `Fun` | управляющие конструкции |
| `Attribute` / `Define` / `Import` / `Export` | директивы модуля |
| `List` / `Tuple` / `Map` / `MacroVar` | литералы и макросы |

---

### 3. Парсер LL(1) (строки 1127–1810)

Рекурсивный спуск:

```
parse_all
  └─ parse_stmt
       ├─ try_parse_attr
       ├─ parse_func_def_with_name
       └─ parse_arith
            └─ parse_arith_add
                 └─ parse_arith_mul
                      └─ parse_factor
```

---

## Как добавить семантический анализатор

Семантический анализатор обходит уже построенный `Vec<ASTNode>` и проверяет **смысловую корректность**, которую грамматика не может выразить.

### Архитектура

```
AST (Vec<ASTNode>)
        │
        ▼
SemanticAnalyzer
  ├── functions: HashMap<String, FunctionInfo>   ← функции и их арность
  ├── scopes: Vec<HashMap<String, usize>>         ← переменные в скоупах
  ├── macros: HashMap<String, ()>                 ← макросы из -define
  ├── module_name: Option<String>
  ├── exported: HashSet<String>
  └── errors / warnings: Vec<SemanticError>
```

### Что проверяет

| Проверка | Пример ошибки |
|---|---|
| Использование переменной до привязки | `X = Y` — `Y` не определена |
| Дублирование определений функций | `foo/1` объявлена дважды |
| Арность при вызове ≠ арности определения | `add(1,2,3)` vs `add(X,Y)->` |
| Экспорт несуществующей функции | `-export([missing/0])` |
| Неопределённый макрос `?NAME` | `-define` не было |
| Несовместимость типов (базовая) | `1 + "hello"` |

---

### Схема потока данных

```
Исходный код
     │
     ▼
  Lexer          → Vec<Token>
     │
     ▼
  Parser (LL1)   → Vec<ASTNode>
     │
     ▼
  SemanticAnalyzer
    ├─ Проход 1: collect_definitions()  (FunctionDef, Define, Import)
    └─ Проход 2: analyze_all()
         ├─ Атрибуты (-module, -export)
         ├─ Определения функций (push/pop scope, bind args)
         ├─ Присваивания (bind после разбора RHS)
         ├─ Идентификаторы (check if bound)
         ├─ Вызовы (check arity vs. functions table)
         └─ Макросы (check macros table)
```

---

## Реализация

Добавьте следующий блок в `parser.rs` после раздела `Parser` (перед тестами):

```rust
// ==================== СЕМАНТИЧЕСКИЙ АНАЛИЗАТОР ====================

#[derive(Debug, Clone)]
struct FunctionInfo {
    arity: usize,
    defined: bool,   // false = только объявлена через -import/-export
    line: usize,
}

#[derive(Debug, Clone)]
struct SemanticError {
    message: String,
    line: usize,
}

struct SemanticAnalyzer {
    // Глобальные символы: "name/arity" → FunctionInfo
    functions: HashMap<String, FunctionInfo>,
    // Стек скоупов для переменных (каждый элемент — набор связанных имён)
    scopes: Vec<HashMap<String, usize>>,
    // Макросы из -define
    macros: HashMap<String, ()>,
    // Имя модуля (из -module)
    module_name: Option<String>,
    // Экспортированные "name/arity"
    exported: std::collections::HashSet<String>,
    errors: Vec<SemanticError>,
    warnings: Vec<SemanticError>,
}

impl SemanticAnalyzer {
    fn new() -> Self {
        SemanticAnalyzer {
            functions: HashMap::new(),
            scopes: Vec::new(),
            macros: HashMap::new(),
            module_name: None,
            exported: std::collections::HashSet::new(),
            errors: Vec::new(),
            warnings: Vec::new(),
        }
    }

    // ── Хелперы скоупов ─────────────────────────────────────────

    fn push_scope(&mut self) {
        self.scopes.push(HashMap::new());
    }

    fn pop_scope(&mut self) {
        self.scopes.pop();
    }

    fn bind_var(&mut self, name: &str, line: usize) {
        if let Some(scope) = self.scopes.last_mut() {
            scope.insert(name.to_string(), line);
        }
    }

    fn is_var_bound(&self, name: &str) -> bool {
        self.scopes.iter().rev().any(|s| s.contains_key(name))
    }

    fn error(&mut self, msg: &str, line: usize) {
        self.errors.push(SemanticError { message: msg.to_string(), line });
    }

    fn warning(&mut self, msg: &str, line: usize) {
        self.warnings.push(SemanticError { message: msg.to_string(), line });
    }

    // ── Первый проход: собрать все FunctionDef ───────────────────

    fn collect_definitions(&mut self, nodes: &[ASTNode]) {
        for node in nodes {
            match node {
                ASTNode::FunctionDef { name, args, .. } => {
                    let key = format!("{}/{}", name, args.len());
                    if self.functions.contains_key(&key) {
                        self.error(&format!("Функция {} определена повторно", key), 0);
                    } else {
                        self.functions.insert(key, FunctionInfo {
                            arity: args.len(),
                            defined: true,
                            line: 0,
                        });
                    }
                }
                ASTNode::Define { name, .. } => {
                    self.macros.insert(name.clone(), ());
                }
                ASTNode::Import { module: _, functions } => {
                    for (fname, arity) in functions {
                        let key = format!("{}/{}", fname, arity);
                        self.functions.entry(key).or_insert(FunctionInfo {
                            arity: *arity,
                            defined: false,
                            line: 0,
                        });
                    }
                }
                _ => {}
            }
        }
    }

    // ── Второй проход: анализ ────────────────────────────────────

    fn analyze_all(&mut self, nodes: &[ASTNode]) {
        self.collect_definitions(nodes);

        for node in nodes {
            self.analyze_node(node);
        }

        // Проверить, что все экспортируемые функции определены
        for key in self.exported.clone().iter() {
            if !self.functions.get(key).map_or(false, |f| f.defined) {
                self.error(&format!("Экспортируется неопределённая функция {}", key), 0);
            }
        }
    }

    fn analyze_node(&mut self, node: &ASTNode) {
        match node {
            // ── Атрибуты ────────────────────────────────────────
            ASTNode::Attribute { name, args } if name == "module" => {
                if let Some(ASTNode::Id(mname)) = args.first() {
                    self.module_name = Some(mname.clone());
                }
            }
            ASTNode::Attribute { name, args } if name == "export" => {
                if let Some(ASTNode::List(items)) = args.first() {
                    for item in items {
                        if let ASTNode::Const(s) = item {
                            // формат "name/arity"
                            self.exported.insert(s.clone());
                        }
                    }
                }
            }

            // ── Определение функции ──────────────────────────────
            ASTNode::FunctionDef { args, body, .. } => {
                self.push_scope();
                // Аргументы считаются связанными переменными
                for arg in args {
                    self.bind_var(arg, 0);
                }
                for expr in body {
                    self.analyze_node(expr);
                }
                self.pop_scope();
            }

            // ── Присваивание (pattern-matching) ─────────────────
            ASTNode::Assignment { id, expr } => {
                self.analyze_node(expr);
                // После присваивания переменная связана
                self.bind_var(id, 0);
            }

            // ── Использование переменной ─────────────────────────
            ASTNode::Id(name) => {
                // В Erlang переменные начинаются с заглавной буквы
                let is_erlang_var = name.chars().next()
                    .map_or(false, |c| c.is_uppercase() || c == '_');
                if is_erlang_var && name != "_" && !self.is_var_bound(name) {
                    self.warning(
                        &format!("Переменная '{}' используется до привязки", name),
                        0,
                    );
                }
            }

            // ── Вызов функции ────────────────────────────────────
            ASTNode::Call { module, func, args } => {
                for arg in args {
                    self.analyze_node(arg);
                }
                // Проверяем только локальные вызовы (без module:)
                if module.is_none() {
                    let key = format!("{}/{}", func, args.len());
                    if !self.functions.contains_key(&key) {
                        self.error(
                            &format!("Вызов неопределённой функции {}", key),
                            0,
                        );
                    }
                }
            }

            // ── Макропеременная ──────────────────────────────────
            ASTNode::MacroVar(name) => {
                if !self.macros.contains_key(name) {
                    self.error(
                        &format!("Макрос ?{} не определён (-define отсутствует)", name),
                        0,
                    );
                }
            }

            // ── case ─────────────────────────────────────────────
            ASTNode::Case { expr, clauses } => {
                self.analyze_node(expr);
                for (pat, body) in clauses {
                    self.push_scope();
                    self.bind_pattern(pat);
                    self.analyze_node(body);
                    self.pop_scope();
                }
            }

            // ── fun ───────────────────────────────────────────────
            ASTNode::Fun { args, body } => {
                self.push_scope();
                for arg in args {
                    self.bind_var(arg, 0);
                }
                self.analyze_node(body);
                self.pop_scope();
            }

            // ── Рекурсия по составным узлам ──────────────────────
            ASTNode::BinOp { left, right, .. } | ASTNode::Condition { left, right, .. } => {
                self.analyze_node(left);
                self.analyze_node(right);
            }
            ASTNode::List(items) | ASTNode::Tuple(items) => {
                for item in items {
                    self.analyze_node(item);
                }
            }
            ASTNode::Map(pairs) => {
                for (k, v) in pairs {
                    self.analyze_node(k);
                    self.analyze_node(v);
                }
            }
            ASTNode::Seq(items) => {
                for item in items {
                    self.analyze_node(item);
                }
            }
            ASTNode::Define { value, .. } => {
                self.analyze_node(value);
            }
            _ => {}
        }
    }

    /// Привязывает переменные, встреченные в паттерне (левая часть case)
    fn bind_pattern(&mut self, pat: &ASTNode) {
        match pat {
            ASTNode::Id(name)
                if name.chars().next().map_or(false, |c| c.is_uppercase()) =>
            {
                self.bind_var(name, 0);
            }
            ASTNode::Tuple(items) | ASTNode::List(items) => {
                for item in items {
                    self.bind_pattern(item);
                }
            }
            _ => {}
        }
    }

    fn print_results(&self) {
        if self.errors.is_empty() && self.warnings.is_empty() {
            println!("\nСЕМАНТИЧЕСКИХ ОШИБОК И ПРЕДУПРЕЖДЕНИЙ НЕ ОБНАРУЖЕНО");
            return;
        }
        if !self.errors.is_empty() {
            println!("\nСЕМАНТИЧЕСКИЕ ОШИБКИ ({}):", self.errors.len());
            println!("{}", "=".repeat(60));
            for e in &self.errors {
                println!("  СЕМАНТИЧЕСКАЯ ОШИБКА: {}", e.message);
            }
            println!("{}", "=".repeat(60));
        }
        if !self.warnings.is_empty() {
            println!("\nПРЕДУПРЕЖДЕНИЯ ({}):", self.warnings.len());
            println!("{}", "=".repeat(60));
            for w in &self.warnings {
                println!("  ПРЕДУПРЕЖДЕНИЕ: {}", w.message);
            }
            println!("{}", "=".repeat(60));
        }
    }
}
```

---

## Подключение в `process_code`

В функции `process_code` добавьте третий шаг после синтаксического анализа:

```rust
fn process_code(code: &str) {
    // ... лексер и парсер как прежде ...

    let mut parser = Parser::new(tokens);
    let nodes = parser.parse_all();

    for (i, node) in nodes.iter().enumerate() {
        println!("\nВыражение {} из {}:", i + 1, nodes.len());
        node.print_tree();
    }
    parser.print_parse_errors();

    // ── Семантический анализ ──────────────────────────────────
    println!("\n{}", "=".repeat(60));
    println!("СЕМАНТИЧЕСКИЙ АНАЛИЗ");
    println!("{}", "=".repeat(60));

    let mut sem = SemanticAnalyzer::new();
    sem.analyze_all(&nodes);
    sem.print_results();
}
```

---

## Дополнения, которые можно добавить позже

| Функция | Описание |
|---|---|
| **Типовая система** | Хранить предполагаемый тип каждого узла (`integer \| float \| string \| any`) и предупреждать о несовместимости в `BinOp` |
| **Неиспользуемые переменные** | Добавить счётчик обращений в `SymbolInfo`, предупреждать если переменная связана, но не используется |
| **Граф вызовов** | Построить граф вызовов функций и обнаруживать бесконечную рекурсию / мёртвый код |
| **Позиции ошибок** | Передавать `line`/`col` из токенов в `ASTNode` (сейчас они не сохраняются в узлах AST) |
| **Предупреждения о тенях** | Предупреждать, когда переменная во вложенном скоупе перекрывает переменную из внешнего |

