# OWX 完整语法书（Grammar Specification v0.5）

OWX 采用 **99% 标准 TypeScript 严格子集 + 1% 顶层编译期注解扩展**（零新增流程控制关键字）：
- 所有表达式、语句、类型标注、泛型、模板字符串、非逃逸箭头函数 `() =>`、`using`、`try / finally`、`void`、`switch`、`while`、`interface`、`type`、`enum` 均完全遵循标准 TypeScript 语法；
- 唯一语法扩展：允许在模块顶层的 `function`、`const`、`let` 前书写 `@decorator` 注解，免去为了迁就原生 `tsc` 而引入无意义的 `class` 壳。

---

## 1. 词法与关键字（100% 原生 TS 集合）

- **空白与注释**：大括号 `{ }` 界定块；`//` 单行注释、`/* ... */` 多行注释。
- **标识符**：`[a-zA-Z_\u4e00-\u9fff][a-zA-Z0-9_\u4e00-\u9fff]*`（推荐变量/函数 `camelCase`，类型/枚举 `PascalCase`，常量 `UPPER_SNAKE_CASE`）。
- **保留关键字（全部为标准 TS 关键字，0 新增）**：
  - 模块：`import`, `from`, `export`
  - 声明：`let`, `const`, `using`, `function`, `async`, `interface`, `type`, `enum`
  - 控制流：`if`, `else`, `switch`, `case`, `default`, `while`, `for`, `of`, `in`, `return`, `break`, `continue`
  - 异步与清理：`await`, `try`, `finally`, `void`
  - 字面量与构造：`true`, `false`, `null`, `new`（仅限内置集合构造如 `new Map<K, V>(...)`）
- **字面量**：
  - 数值：`0`、`42`、`3.14`（统一为 `number`，底层 32 位浮点；时间统一以秒为单位，如需单位可读性可用标准库函数 `sec(1)` / `ms(250)`）；
  - 字符串：`"..."` 或标准 TS 模板字符串 `` `值：${expr}` ``（超过 3 个插值参数由编译器自动嵌套拆分 `自定义字符串`；在动态 `reeval` 位置自动检查 `${expr}` 捕获安全并推导最小刷新掩码）。

### 显式禁用的 JS/TS 动态子集（编译期直接报错）
- `var`、`undefined`、`==`、`!=`（统一使用 `let`/`const`、`null`、`===`/`!==`）；
- `class`、`this`、`extends`、`implements`、`super`、原型链、用户自定义 `new`；
- `throw` / `catch`（OWX 无运行期异常系统，仅保留 `try { ... } finally { ... }`）；
- 逃逸闭包（将 `() => ...` 赋给普通变量、返回、存入数组/Map，或在箭头内捕获可变 `let`）；
- `any`、隐式动态属性增删、`eval`、反射。

---

## 2. 顶层结构（EBNF）

```ebnf
Program         = { TopItem } ;

TopItem         = { Decorator } (
                    ImportDecl
                  | ExportDecl
                  | VarDecl
                  | FunctionDecl
                  | InterfaceDecl
                  | TypeAliasDecl
                  | EnumDecl
                  ) ;

Decorator       = "@" Ident [ "(" [ ArgList ] ")" ] ;
```

- 顶层 `Decorator` 为 OWX 相对标准 TS 的**唯一文法扩展**；
- 贴有 `@on(...)` 或 `@bind(...)` 的顶层函数为编译期展开的静态入口，禁止在运行期代码中直接调用；
- 贴有 `@comptime` 的函数仅在编译期求值，不生成 `.ow` 运行时代码；
- 贴有 `@extern` 的顶层声明以 `;` 结尾（无初始化器/函数体），仅允许出现在隔离的 FFI 适配模块中。

---

## 3. 声明与类型（标准 TS 语法）

```ebnf
ImportDecl      = "import" "{" ImportSpec { "," ImportSpec } [ "," ] "}" "from" String ";"
                | "import" Ident "from" String ";" ;
ImportSpec      = Ident [ "as" Ident ] ;

ExportDecl      = "export" ( VarDecl | FunctionDecl | InterfaceDecl | TypeAliasDecl | EnumDecl ) ;

VarDecl         = ( "let" | "const" ) Ident [ ":" Type ] [ "=" Expr ] ";" ;

InterfaceDecl   = "interface" Ident [ TypeParams ] "{" { FieldSig } "}" ;
FieldSig        = Ident [ "?" ] ":" Type ( ";" | "," ) ;

TypeAliasDecl   = "type" Ident [ TypeParams ] "=" Type ";" ;

EnumDecl        = "enum" Ident "{" EnumVariant { "," EnumVariant } [ "," ] "}" ;
EnumVariant     = Ident [ "=" Expr ] ;

FunctionDecl    = [ "async" ] "function" Ident [ TypeParams ]
                  "(" [ ParamList ] ")" [ ":" Type ] ( Block | ";" ) ;

TypeParams      = "<" Ident { "," Ident } ">" ;
ParamList       = Param { "," Param } [ "," ] ;
Param           = Ident [ "?" ] ":" Type [ "=" Expr ] ;

Type            = UnionType ;
UnionType       = PrimaryType { "|" PrimaryType } ;
PrimaryType     = Ident [ "<" Type { "," Type } ">" ]
                | "{" { FieldSig } "}"
                | "[" Type { "," Type } "]"
                | PrimaryType "[]"
                | "(" [ ParamList ] ")" "=>" Type       (* 仅限内置 API 声明中的非逃逸回调形参位 *)
                | "(" Type ")"
                ;
```

---

## 4. 语句（100% 标准 TS 语句）

```ebnf
Block           = "{" { Stmt } "}" ;

Stmt            = VarDecl
                | UsingStmt
                | TryFinallyStmt
                | IfStmt
                | SwitchStmt
                | WhileStmt
                | ForStmt
                | ReturnStmt
                | BreakStmt
                | ContinueStmt
                | ExprStmt
                ;

UsingStmt       = "using" Ident "=" Expr ";" ;
TryFinallyStmt  = "try" Block "finally" Block ;

IfStmt          = "if" "(" Expr ")" ( Block | Stmt ) [ "else" ( IfStmt | Block | Stmt ) ] ;
SwitchStmt      = "switch" "(" Expr ")" "{" { SwitchCase } [ DefaultCase ] "}" ;
SwitchCase      = "case" Expr ":" { Stmt } ;
DefaultCase     = "default" ":" { Stmt } ;

WhileStmt       = { Decorator } "while" "(" Expr ")" Block ;
ForStmt         = { Decorator } "for" "(" ( "let" | "const" ) Ident ( "of" | "in" ) Expr ")" Block ;

ReturnStmt      = "return" [ Expr ] ";" ;
BreakStmt       = "break" ";" ;
ContinueStmt    = "continue" ";" ;
ExprStmt        = Expr ";" ;
```

### 关键语义约束
- `using` 绑定的资源句柄**不可逃逸**；
- `try { ... } finally { ... }` 禁止写 `catch`，且 `finally` 块内禁止 `await`；
- `switch` 对 `enum` 做静态穷举检查；
- 裸写返回 `Task<T>` 的调用表达式（既无 `await`、也未赋值变量或加 `void`）直接编译报错。

---

## 5. 表达式、非逃逸箭头与运算符优先级

```ebnf
ArgList         = Expr { "," Expr } [ "," ] ;

ArrowExpr       = [ "async" ] ( Ident | "(" [ ArrowParams ] ")" ) "=>" ( Expr | Block ) ;
ArrowParams     = ArrowParam { "," ArrowParam } [ "," ] ;
ArrowParam      = Ident [ ":" Type ] ;

ObjectLit       = "{" [ FieldInit { "," FieldInit } [ "," ] ] "}" ;
FieldInit       = Ident ":" Expr | Ident ;
ArrayLit        = "[" [ Expr { "," Expr } [ "," ] ] "]" ;
NewExpr         = "new" Ident [ "<" Type { "," Type } ">" ] "(" [ ArgList ] ")" ;
```

- **非逃逸箭头限制**：`ArrowExpr` 只能直接写在内置高阶 API / 注解的回调形参位（如 `@bind((self) => ...)`、`rising(() => ...)`、`onExit(() => ...)`、`abortWhen(evt, async () => ...)`、`arr.filter(e => ...)`），且只能捕获外层 `const` 绑定与顶层状态，禁止捕获可变 `let`。

### 运算符优先级（由高到低，与标准 TS 一致）

| 优先级 | 运算符 | 结合性 | 说明 |
|---|---|---|---|
| 1 | `()` `[]` `.` `?.` | 左结合 | 调用、索引、成员访问、可选链 |
| 2 | `!` `-` `await` `void` | 右结合 | 逻辑非、一元负、挂起等待、显式丢弃 `Task` |
| 3 | `**` | 右结合 | 幂运算 |
| 4 | `*` `/` `%` | 左结合 | 乘、除、取余 |
| 5 | `+` `-` | 左结合 | 加、减 |
| 6 | `<` `<=` `>` `>=` | 左结合 | 大小比较 |
| 7 | `===` `!==` | 左结合 | 相等比较（底层映射 Workshop `==` / `!=`） |
| 8 | `&&` | 左结合 | 短路逻辑与 |
| 9 | `||` | 左结合 | 短路逻辑或 |
| 10 | `??` | 左结合 | 空值合并（`a ?? fallback`） |
| 11 | `? :` | 右结合 | 条件三目运算 |
| 12 | `=` `+=` `-=` `*=` `/=` | 右结合 | 赋值与复合赋值 |
