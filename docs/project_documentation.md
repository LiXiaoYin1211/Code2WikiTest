# Code2Doc / Code2Wiki MVP 项目文档

## 1. 项目目标

本项目实现一套本地可运行的 Code2Doc / Code2Wiki MVP，目标是把 Python/FastAPI 仓库转换为结构化审计事实、单文档 Code2Doc 和多页面 Wiki。

当前架构明确区分三类产物：

1. `intermediate/`：扫描、AST 静态解析、函数引用、模块关系和 LLM 输入等中间事实层。
2. `final/`：兼容的单文档 Code2Doc 输出。
3. `wiki/`：基于 WikiPlan 逐页生成的 Code2Wiki 输出。

## 2. 整体架构

```mermaid
flowchart LR
    A[Local repo path] --> B[scanner.py]
    B --> C[FileRecord]
    C --> D[parser.py AST]
    D --> E[Symbol / Route / Import / FunctionRef]
    E --> F[RepoAnalysis]
    F --> G[module_graph]
    G --> H[wiki_plan_input]
    H --> I[LLM plans Wiki]
    I --> J[wiki_plan.json]
    J --> K[page scoped inputs]
    K --> L[LLM generates pages]
    L --> M[wiki/*.md]
```

## 3. 核心数据模型

`models.py` 定义事实层：

- `FileRecord`：文件路径、语言、大小、sha256、是否测试文件、是否配置文件、模块归属。
- `SymbolRecord`：函数/类名称、类型、文件、起止行、签名、docstring、模块归属。
- `RouteRecord`：HTTP 方法、路径、handler、文件、行号、tags、summary、模块归属。
- `ImportRecord`：导入所在文件、模块、导入对象、行号。
- `FunctionRefRecord`：函数调用/引用关系，包含 caller、callee、file、line、ref_kind、confidence。
- `RepoAnalysis`：聚合所有事实以及技术栈、入口候选、测试命令。

## 4. AST 静态解析

`parser.py` 使用 Python 标准库 `ast`：

- 抽取函数、异步函数、类、签名、docstring、起止行。
- 抽取 `import` / `from ... import ...`。
- 抽取 FastAPI 路由装饰器，例如 `@app.get`、`@router.post`。
- 抽取 `ast.Call`，识别函数调用与引用关系。

函数引用输出保存为：

```text
intermediate/metadata/function_refs.json
```

函数引用记录包含：

- `caller`
- `caller_file`
- `caller_module`
- `callee`
- `callee_raw`
- `callee_module`
- `ref_kind`
- `line`
- `confidence`

## 5. 模块关系图

`graph.py` 基于 imports、routes 和 function_refs 构建模块关系：

```text
intermediate/metadata/module_graph.json
```

它包含：

- 每个模块的文件、路由、关键函数、类。
- 模块 import 关系。
- 函数调用形成的模块间边。
- 每条边的 evidence。

## 6. Wiki 规划

`wiki_planner.py` 先生成规划输入：

```text
intermediate/metadata/wiki_plan_input.json
```

再生成 Wiki 结构：

```text
intermediate/metadata/wiki_plan.json
```

LLM 在这个阶段只负责规划页面结构，不直接写正文。fallback 模式会生成默认 WikiPlan。

默认页面包括：

- `overview.md`
- `architecture.md`
- `api/index.md`
- `dependencies.md`
- `function_refs.md`
- `modules/*.md`

## 7. 逐页 Wiki 生成

`wiki_generator.py` 根据 WikiPlan 逐页生成：

```text
wiki/
├── index.md
├── overview.md
├── architecture.md
├── api/index.md
├── dependencies.md
├── function_refs.md
├── modules/*.md
└── navigation.json
```

每页都有独立 scoped input，保存在：

```text
intermediate/metadata/wiki_page_inputs/*.json
```

模块页的 scoped input 会重点包含：

- 当前模块 files/symbols/routes/imports。
- 与当前模块相关的 function_refs。
- related module graph evidence。

## 8. LLM 输入控制

系统避免把完整 `analysis.json` 直接送给 LLM：

- 完整事实保存在 `intermediate/metadata/*.json`。
- Code2Doc final 使用 `llm_inputs/*.json`。
- Code2Wiki 页面使用 `wiki_page_inputs/*.json`。

这样每次 LLM 调用只看到当前文档或页面需要的事实。

## 9. CLI 使用

```bash
python -m code2doc_mvp.cli analyze <repo_dir> --output <output_dir>
```

无 LLM 静态降级：

```bash
python -m code2doc_mvp.cli analyze <repo_dir> --output <output_dir> --no-llm
```

## 10. .env 配置

```env
DEEPSEEK_API_KEY=your-key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat
LLM_PROVIDER=deepseek
```

## 11. 质量与后续路线

当前质量检查覆盖 `final/` Markdown。后续建议增加 `wiki_quality.py`，检查：

- WikiPlan 页面是否全部生成。
- navigation 是否断链。
- 模块页是否覆盖所有模块。
- 模块页是否包含函数调用与引用关系。
- Evidence 是否为空。
