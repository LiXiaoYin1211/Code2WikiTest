# Code2Wiki 项目总结

> 本文档基于对工作区 `Code2Wiki` 全部源代码的完整梳理撰写，覆盖项目定位、架构设计、核心模块、数据流、产物结构与使用方式。

## 1. 项目概览

| 项目 | 内容 |
|---|---|
| **项目名称** | Code2Doc / Code2Wiki MVP |
| **定位** | 本地可运行的"代码转文档"工具：将 Python/FastAPI 仓库自动转换为结构化审计事实（intermediate）、单文档 Code2Doc（final）与多页面 Wiki（wiki） |
| **技术栈** | Python ≥ 3.11、标准库 `ast`、FastAPI / Uvicorn（可选）、DeepSeek / Qwen 等 OpenAI 兼容 LLM |
| **版本** | `0.1.0`（包版本，`api.py` 中标注 API 版本 `0.3.0`） |
| **核心思路** | 先做确定性静态分析（扫描 + AST 抽取）建立"事实层"，再让 LLM 仅基于 scoped 事实生成文档，杜绝 LLM 编造 |
| **工作区结构** | `code2doc_mvp/`（工具本体）、`CodeTest/`（被分析的目标仓库样例及其生成产物）、`docs/`（设计文档与本文档）、`reports/`（空目录）、`README.md`、`pyproject.toml`、`requirements.txt`、`.env`（LLM 密钥，不入库） |

## 2. 项目目标与设计原则

项目把"代码理解"拆成**可审计的静态事实**与**由 LLM 生成的行文**两层，这是其最核心的设计决策：

1. **事实与解释分离**：扫描、AST 解析结果（文件/符号/路由/依赖/函数引用）全部落盘为 JSON 中间产物，作为唯一事实来源；LLM 只负责把它组织成可读文档，且被系统提示词严格约束"不得编造中间结果之外的内容"。
2. **分层产物**：
   - `intermediate/`：事实层 + LLM 输入（审计用）；
   - `final/`：兼容的单文档 Code2Doc（用户阅读用）；
   - `wiki/`：基于 WikiPlan 逐页生成的多页面 Code2Wiki（用户阅读用）。
3. **Scoped Input（裁剪输入）**：避免把完整事实一股脑塞给 LLM。每次 LLM 调用只看到当前文档/页面所需的事实子集，控制成本与上下文噪声。
4. **静态降级**：无 API Key 时（`--no-llm`）自动生成标注 `Static Fallback` 的静态文档，保证整条流水线无 LLM 也能跑通。
5. **质量检查**：对生成的 Markdown 自动打分，检查一级标题、Evidence 完整性、非自包含表达与未知标记。

整体数据流水线：

```mermaid
flowchart LR
    A[本地仓库路径] --> B[scanner.py 扫描]
    B --> C[FileRecord]
    C --> D[parser.py AST 解析]
    D --> E[Symbol / Route / Import / FunctionRef]
    E --> F[RepoAnalysis 聚合]
    F --> G[graph.py 模块关系图]
    G --> H[wiki_planner.py 规划输入]
    H --> I[LLM 规划 Wiki 结构]
    I --> J[wiki_plan.json]
    J --> K[逐页 scoped inputs]
    K --> L[LLM 逐页生成]
    L --> M[wiki/*.md]
```

## 3. 目录结构

```text
Code2Wiki/
├── code2doc_mvp/                  # 工具本体（核心包，15 个 .py 文件，约 2200 行）
│   ├── __init__.py                # 包版本
│   ├── models.py                  # 事实层数据模型（dataclass）
│   ├── scanner.py                 # 仓库扫描：文件清单、语言识别、sha256
│   ├── parser.py                  # AST 静态解析：符号/路由/导入/函数引用
│   ├── repo_map.py                # 技术栈、入口候选、测试命令识别、目录树渲染
│   ├── graph.py                   # 模块关系图（import/函数调用边 + evidence）
│   ├── analyzer.py                # 编排入口：analyze_repository / analyze_to_docs
│   ├── generator.py               # 中间产物写出 + final/ 单文档生成（LLM 或静态）
│   ├── quality.py                 # Markdown 质量检查与打分
│   ├── wiki_planner.py            # Wiki 页面结构规划（LLM 或默认 fallback）
│   ├── wiki_generator.py          # Wiki 逐页生成 + 导航/index
│   ├── llm.py                     # LLM 客户端（DeepSeek/Qwen，纯标准库实现）
│   ├── prompts.py                 # 全部提示词模板与版本号
│   ├── cli.py                     # 命令行入口
│   └── api.py                     # FastAPI HTTP 接口
├── CodeTest/                      # 被分析的目标仓库样例（3D 资产描述生成服务）
│   ├── CloudServer/               # CloudServer 源码（Base/ + Service/ 两个子包）
│   └── Docs/                      # Code2Doc/Code2Wiki 工具在该仓库上的真实输出
│       ├── final/                 # 单文档产物
│       ├── intermediate/          # 事实层与 LLM 输入产物
│       └── wiki/                  # 多页面 Wiki 产物
├── docs/
│   ├── project_documentation.md   # 官方设计文档
│   └── code2wiki_project_summary.md  # 本文档
├── README.md                      # 使用说明
├── pyproject.toml                 # 打包配置（code2doc 命令入口）
├── requirements.txt               # API 依赖（fastapi/uvicorn）
├── .env                           # LLM API Key 配置（敏感，不入 Git）
└── reports/                       # 空目录
```

## 4. 核心数据模型（`models.py`）

全部为 `dataclass`，提供统一的 `to_dict()` 序列化，是贯穿全流程的"事实记录"：

| 模型 | 字段（要点） | 含义 |
|---|---|---|
| `FileRecord` | path, language, size, sha256, is_test, is_config, module | 仓库文件元数据 |
| `SymbolRecord` | name, kind(function/async_function/class), file, start_line, end_line, signature, docstring, module | 函数/类符号 |
| `RouteRecord` | method, path, function, file, line, tags, summary, module | FastAPI 路由 |
| `ImportRecord` | file, module, imported, line | import 依赖 |
| `FunctionRefRecord` | caller, caller_file, caller_module, caller_line, callee, callee_raw, callee_module, ref_kind(local_call/imported_call/attribute_call), confidence(high/medium/low), line | 函数调用/引用关系 |
| `RepoAnalysis` | root, files, symbols, routes, imports, tech_stack, entry_candidates, test_commands, function_refs | 全仓库聚合的事实层容器 |

## 5. 静态分析流水线

### 5.1 仓库扫描（`scanner.py`）

- 递归遍历目录（`rglob`），跳过 20 余种常见目录（`.git`、`__pycache__`、`node_modules`、`venv` 等）。
- 按后缀映射语言（Python/JS/TS/Java/Go/Rust/C/C++/Markdown/YAML/JSON/TOML 等），单文件超过 1MB 跳过。
- 计算每个文件的 `sha256`，用于唯一标识与变更检测。
- 智能归类：识别测试文件（`tests/` 前缀、`test_*.py`、`*_test.py`）、配置文件（`pyproject.toml`、`requirements.txt`、`.env.example`、Docker 文件等）、模块归属（`src`/`app`/`service` 等一级目录归并为模块名）。

### 5.2 AST 解析（`parser.py`）

仅用标准库 `ast` 完成对 Python 文件的静态抽取：

- **符号**：函数、异步函数、类；重构签名（含 `*args`/`**kwargs`/`async` 前缀），提取 docstring 与起止行。
- **路由**：识别 `@app.get`、`@router.post` 等装饰器（HTTP 方法集合：get/post/put/delete/patch/options/head），解析路径、tags、summary。
- **导入**：`import` 与 `from ... import ...`（含相对导入的 `.` 层级）。
- **函数引用**（本项目特色）：遍历所有 `ast.Call`，结合本地函数集合与导入别名映射，将调用分为 `local_call`（置信度高）、`imported_call`、`attribute_call`，记录 caller/callee/文件/行号/置信度，为后续模块间调用关系分析提供事实基础。

### 5.3 仓库画像（`repo_map.py`）

- `detect_tech_stack`：按语言 + 导入特征识别技术栈（FastAPI/Flask/Django/Pydantic/SQLAlchemy/pytest/pyproject 等）。
- `detect_entry_candidates`：根据 `main.py`/`app.py`/`server.py` 等约定名、含路由的文件、导入 `uvicorn` 的文件找出入口候选。
- `suggest_test_commands`：根据测试文件与依赖生成建议命令（`python -m pytest`、`pip install -e .` 等）。
- `render_tree`：渲染 ASCII 目录树；`summarize_modules`：统计各模块文件/符号/路由/测试数。

### 5.4 模块关系图（`graph.py`）

`build_module_graph` 聚合三类关系构建模块级依赖图：

- **import 边**：模块 A import 模块 B 内的包 → `A → B (reason=import)`；
- **函数调用边**：模块 A 的函数调用模块 B 的函数 → `A → B (reason=function_call)`；
- 每条边携带 `evidence`（`file:line` 列表），可审计；
- 每个模块记录 files/routes/key_functions/classes/imports_from/external_imports/calls_to/called_by/external_calls。

产物为 `intermediate/metadata/module_graph.json`。

### 5.5 分析编排（`analyzer.py`）

- `analyze_repository`：扫描 → 逐文件 AST 解析 → 技术栈/入口/测试命令识别 → 排序汇总为 `RepoAnalysis`。
- `analyze_to_docs`：完整流水线 —— 构建 LLM 输入 → 写中间产物 → 建 LLM 客户端 → 生成 final 文档 → 生成 Wiki → 汇总 `run.json` 与质量结果。

## 6. 文档生成

### 6.1 单文档 Code2Doc（`generator.py`）

- **Scoped 输入构建**：`build_scoped_llm_inputs` 按目标文档裁剪事实——
  - `repository.json`：仓库画像 + 全模块明细；
  - `architecture.json`：路由总览 + 按模块的依赖 Top30；
  - `api_reference.json`：全部路由（上限 300 条）；
  - `dependencies.json`：外部依赖频次 Top100 + 导入明细；
  - `modules/<模块>.json`：单模块的 files/symbols/routes/imports（各设截断上限）。
- **LLM 生成**：`generate_final_docs` 对每份文档调用一次 LLM（temperature 0.2），调用失败自动回退到静态渲染（`render_static_*` 系列，含目录树、API 表、依赖表、模块表），并记录状态到 `llm_output.json`。
- **静态渲染器**：`render_static_index`、`render_repo_map`、`render_api_reference`、`render_dependencies`、`render_module_doc`、`render_static_repository_analysis`，全部由事实表驱动。
- **质量检查**：生成完成后对 `final/` 全部 md 执行检查并写入 `run.json`。

### 6.2 质量检查（`quality.py`）

对每个 Markdown 文件检查：缺失一级标题、Evidence 章节为空、存在非自包含表达（"详见上文"/"see above" 等）、出现 "Unknown" 标记；按每类问题扣 15 分，并校验必需文档（index/repository_analysis/api_reference）是否存在。

### 6.3 Wiki 规划（`wiki_planner.py`）

- 先生成 `wiki_plan_input.json`（仓库画像 + 各模块概览 + 路由/依赖/函数引用摘要 + 模块图边）。
- LLM 只负责输出页面结构 JSON（`wiki_plan.json`）；失败则使用 `default_wiki_plan` 兜底。
- `validate_wiki_plan` 强制校正：保证存在 overview 页、每个模块都有模块页。
- 默认页面：overview / architecture / api / dependencies / function_refs / modules/*。

### 6.4 Wiki 逐页生成（`wiki_generator.py`）

- 每页一个独立 scoped input（存 `intermediate/metadata/wiki_page_inputs/<page_id>.json`）：
  - overview 页：仓库画像 + 模块概览 + Top 路由/依赖；
  - architecture 页：完整模块图 + 路由/依赖摘要；
  - api 页：全部路由 + handler 的函数引用；
  - dependencies 页：外部依赖频次 + import 边；
  - function_refs 页：按模块分组的函数引用 + 跨模块调用边；
  - module 页：模块画像 + 与本模块相关的函数引用 + 路由/导入。
- 生成 `wiki/index.md`（导航入口）与 `wiki/navigation.json`。

## 7. LLM 集成（`llm.py` + `prompts.py`）

- **零依赖客户端**：`OpenAICompatibleClient` 仅用标准库 `urllib` 实现 OpenAI 兼容的 `/chat/completions` 调用，无需 `openai` SDK。
- **多提供商**：`DeepSeekConfig/Client`（默认 `deepseek-chat`）、`QwenConfig/Client`（`qwen3-32b`，支持 DashScope API Key）；`build_llm_client` 按 provider 分发，`none/off/disabled` 表示禁用。
- **配置来源**：`.env` 文件（cwd、仓库根、显式指定三处按优先级合并）+ 环境变量；支持 `DEEPSEEK_API_KEY/BASE_URL/MODEL`、`QWEN_*`、`OPENAI_BASE_URL`、`LLM_PROVIDER` 等键。
- **提示词工程**（`prompts.py`）：系统提示词强约束"只基于结构化中间结果、不编造、带 evidence、证据不足明说、输出裸 Markdown"；5 份 final 文档模板 + Wiki 规划/页面模板，全部带 `PROMPT_VERSION` 版本号便于追踪。

## 8. 交互入口

### 8.1 CLI（`cli.py`）

```bash
# 完整流程（配置了 API Key 时自动调用 LLM）
python -m code2doc_mvp.cli analyze <repo_dir> --output <out_dir>

# 无 LLM 静态降级
python -m code2doc_mvp.cli analyze <repo_dir> --output <out_dir> --no-llm

# 指定 .env / 提供商 / JSON 输出
python -m code2doc_mvp.cli analyze <repo> -o <out> --env-file path/.env --provider deepseek --json
```

同时保留隐藏的高级参数（`--api-key`、`--base-url`、`--model` 等）以兼容旧用法；`pyproject.toml` 注册了 `code2doc` 命令别名。

### 8.2 HTTP API（`api.py`）

- `GET /health`：健康检查；
- `POST /api/repos/analyze`：请求体 `{repo_path, output_dir, env_file?, no_llm?, provider?, api_key?, base_url?, model?}`，同步返回分析结果（含目录路径、统计、LLM 状态、质量）。

启动方式：`python -m uvicorn code2doc_mvp.api:app --host 127.0.0.1 --port 8000`（需安装 `requirements.txt` 中的 fastapi/uvicorn）。

## 9. 输出产物详解

以分析 `CodeTest` 仓库为例（见 `CodeTest/Docs/run.json`，LLM 已启用、质量检查 6 份文档全部 100 分）：

```text
out/
├── intermediate/                      # 事实层 + LLM 输入（审计用）
│   ├── metadata/
│   │   ├── repo_map.json              # 扫描结果
│   │   ├── symbols.json               # AST 符号
│   │   ├── routes.json                # AST 路由
│   │   ├── imports.json               # AST 导入
│   │   ├── function_refs.json         # 函数调用/引用关系
│   │   ├── module_graph.json          # 模块关系图（边 + evidence）
│   │   ├── analysis.json              # 完整 RepoAnalysis
│   │   ├── llm_input.json             # 总 LLM 输入入口
│   │   ├── llm_inputs/                # 按 final 文档裁剪的 scoped inputs
│   │   ├── wiki_plan_input.json       # Wiki 规划输入
│   │   ├── wiki_plan.json             # Wiki 页面规划
│   │   ├── wiki_page_inputs/          # 逐页 scoped inputs
│   │   └── llm_output.json            # LLM 输出状态/错误/质量
│   └── static_docs/                   # 静态中间文档（审计，非最终）
├── final/                             # 单文档 Code2Doc（用户阅读）
│   ├── index.md
│   ├── repository_analysis.md
│   ├── architecture.md
│   ├── api_reference.md
│   ├── dependencies.md
│   └── modules/*.md
├── wiki/                              # 多页面 Code2Wiki（用户阅读）
│   ├── index.md                       # 导航入口
│   ├── navigation.json
│   ├── overview.md
│   ├── architecture.md
│   ├── api/index.md
│   ├── dependencies.md
│   ├── function_refs.md
│   └── modules/*.md
└── run.json                           # 运行摘要（LLM 状态、质量、wiki 页状态）
```

## 10. 内置样例仓库：CodeTest / CloudServer

`CodeTest/` 是工具在真实项目上的运行样例，其 `Docs/` 目录完整展示了工具的输出。

**CloudServer（被分析对象）**：一个基于 FastAPI 的"3D 资产描述生成服务"，用于 UE5 资产的智能检索：

- 通过 Qwen3-VL 视觉模型为 3D 资产缩略图生成多维结构化描述并向量化，构建 FAISS 索引，支持语义检索与重排（bge-reranker / QwenReranker）。
- 核心模块：`AssetCaptionGenerator`（VL 描述生成）、`QueryAnalyzer`（查询意图分析）、`TextEncoder`（Qwen3-Embedding 向量编码）、`UnifiedSearcher`（五维度检索合并）、`UnifiedIndexBuilder`（HNSW 索引构建）、`AsyncTaskManager`/`TaskProcessor`（优先级异步任务）、`AssetCacheManager`（按用户缓存资产）、多个 `*_executor` 任务执行器。
- 对外 API（由工具从 `cloud_server.py` 的 AST 中抽取）：`POST /chat/completions`（生成描述/查询分析，支持流式）、`POST /otas/UpdateAssetIndex`、`POST /otas/QueryUpdateAssetIndexProgress`、`POST /otas/SearchUserAsset`、`GET /health`、`GET /`。
- 主要依赖：torch、transformers、sentence_transformers、faiss、fastapi、pydantic、aiohttp。

**生成产物样例**（`CodeTest/Docs/wiki/overview.md`）：工具正确输出"28 个文件、327 个符号、6 条路由、318 个导入、2104 次函数引用"等统计，并以表格列出全部路由与外部依赖 —— 直观体现了"事实层驱动 + LLM 行文"的效果。

## 11. 配置与使用

`.env`（放在执行目录或仓库根，最少只需 API Key）：

```env
DEEPSEEK_API_KEY=your-key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat
LLM_PROVIDER=deepseek
```

运行测试：

```bash
python -m compileall -q code2doc_mvp
python -m unittest discover -s tests -v
```

## 12. 设计亮点与潜在改进

**亮点**

1. 事实与生成分离，杜绝幻觉：LLM 只能"引用"静态事实，且每条关键结论要求带 `file:line` 级 evidence。
2. 纯标准库实现 LLM 客户端，零额外依赖即可联网生成。
3. Scoped Input 机制精细控制每次 LLM 调用的输入规模（各维度设截断上限与 `truncated` 标记）。
4. 全链路静态降级，无 Key 也能产出可读文档。
5. 函数引用抽取（含置信度分级）为模块依赖分析提供了比单纯 import 更深的调用级视角。

**局限与后续路线**（官方设计文档亦指出）

- 目前只解析 Python/AST；非 Python 文件仅作元数据。
- AST 对动态调用（反射、工厂模式）识别有限，`attribute_call` 置信度低。
- 质量检查仅覆盖 `final/`，官方建议新增 `wiki_quality.py`：校验 WikiPlan 页面全覆盖、navigation 断链、模块页是否含函数调用关系、Evidence 是否为空。
- `reports/` 目录为空，尚未接入报告类输出。
- 同步 API 对大仓库耗时长，可考虑异步任务队列。

## 13. 附录：code2doc_mvp 文件功能速查

| 文件 | 行数 | 职责 |
|---|---|---|
| `models.py` | 103 | 事实层数据模型 |
| `scanner.py` | 125 | 仓库扫描与文件归类 |
| `parser.py` | 234 | AST 静态解析（符号/路由/导入/函数引用） |
| `repo_map.py` | 97 | 技术栈/入口/测试命令识别、目录树 |
| `graph.py` | 139 | 模块关系图构建 |
| `analyzer.py` | 104 | 分析编排（CLI/API 共用） |
| `generator.py` | 545 | 中间产物写出 + final 文档生成 |
| `quality.py` | 39 | Markdown 质量检查 |
| `wiki_planner.py` | 100 | Wiki 结构规划 |
| `wiki_generator.py` | 194 | Wiki 逐页生成与导航 |
| `llm.py` | 227 | LLM 客户端（DeepSeek/Qwen） |
| `prompts.py` | 79 | 提示词模板与版本 |
| `cli.py` | 69 | 命令行入口 |
| `api.py` | 54 | FastAPI HTTP 接口 |
| `__init__.py` | 3 | 包版本 |
