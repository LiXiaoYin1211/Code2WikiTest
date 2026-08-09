# Code2Doc MVP

一个本地可运行的 Code2Doc MVP。它先扫描仓库并用 Python AST 抽取结构化中间结果，再把这些中间结果作为 DeepSeek LLM 输入，最终输出由 LLM 生成的仓库解析文档。

## 核心变化

- 扫描、AST、RepoAnalysis 不再作为最终 Doc 主体，而是保存在 `intermediate/` 中作为事实层和 LLM 输入。
- AST 额外抽取函数调用/引用关系，形成 `function_refs.json`，并聚合成 `module_graph.json`。
- 最终用户阅读的单文档 Code2Doc 保存在 `final/`，多页面 Code2Wiki 保存在 `wiki/`。
- LLM 先规划 `wiki_plan.json`，再基于逐页 scoped input 生成 Wiki 页面。
- API Key 通过 `.env` 保存，常用命令只需要输入仓库目录和输出目录。

## .env 配置

在被分析仓库根目录，或当前执行目录，创建 `.env`：

```env
DEEPSEEK_API_KEY=your-deepseek-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat
LLM_PROVIDER=deepseek
```

最少只需要：

```env
DEEPSEEK_API_KEY=your-deepseek-api-key
```

不要把真实 `.env` 提交到 Git。

## 最简使用

在本项目根目录执行：

```bash
C:/Users/hynnzhang/.workbuddy/binaries/python/versions/3.13.12/python.exe -m code2doc_mvp.cli analyze examples/sample_fastapi --output out/code2doc_final
```

如果 `.env` 中配置了 `DEEPSEEK_API_KEY`，会自动调用 DeepSeek 生成最终 Doc。

输出结构：

```text
out/code2doc_final/
├── final/
│   ├── index.md
│   ├── repository_analysis.md
│   ├── architecture.md
│   ├── api_reference.md
│   ├── dependencies.md
│   └── modules/
├── intermediate/
│   ├── metadata/
│   │   ├── repo_map.json
│   │   ├── symbols.json
│   │   ├── routes.json
│   │   ├── imports.json
│   │   ├── function_refs.json
│   │   ├── module_graph.json
│   │   ├── analysis.json
│   │   ├── llm_input.json
│   │   ├── llm_inputs/
│   │   ├── wiki_plan_input.json
│   │   ├── wiki_plan.json
│   │   ├── wiki_page_inputs/
│   │   └── llm_output.json
│   └── static_docs/
├── wiki/
│   ├── index.md
│   ├── overview.md
│   ├── architecture.md
│   ├── api/
│   ├── modules/
│   ├── dependencies.md
│   └── function_refs.md
└── run.json
```

## 输出说明

### `intermediate/`

中间结果目录，用于审计和作为 LLM 输入：

- `metadata/repo_map.json`：仓库扫描结果。
- `metadata/symbols.json`：AST 抽取的函数/类。
- `metadata/routes.json`：AST 抽取的 FastAPI 路由。
- `metadata/imports.json`：AST 抽取的 import 依赖。
- `metadata/function_refs.json`：AST 抽取的函数调用/引用关系。
- `metadata/module_graph.json`：基于 imports、routes、function_refs 聚合的模块关系图。
- `metadata/wiki_plan_input.json`：LLM 规划 Wiki 结构时使用的输入。
- `metadata/wiki_plan.json`：LLM 或 fallback 生成的 Wiki 页面规划。
- `metadata/wiki_page_inputs/`：逐页生成 Wiki 时使用的 scoped inputs。
- `metadata/analysis.json`：完整 `RepoAnalysis`，保留全部扫描和 AST 事实，供审计。
- `metadata/llm_input.json`：去除顶层重复明细后的总 LLM 输入入口，包含 `repo_profile` 和模块级上下文。
- `metadata/llm_inputs/`：按最终文档裁剪后的 scoped inputs，例如 `api_reference.json` 只含路由相关上下文，`dependencies.json` 只含依赖相关上下文。
- `metadata/llm_output.json`：LLM 输出状态、错误和质量结果。
- `static_docs/`：静态中间文档，仅用于审计，不是最终 Doc。

### `wiki/`

多页面 Code2Wiki 目录，基于 `wiki_plan.json` 逐页生成：

- `index.md`：Wiki 导航入口。
- `overview.md`：项目总览。
- `architecture.md`：架构与模块关系。
- `api/index.md`：接口文档。
- `modules/*.md`：模块页，重点包含函数调用与引用关系。
- `dependencies.md`：依赖关系。
- `function_refs.md`：函数调用与引用索引。

### `final/`

兼容的单文档 Code2Doc 目录，用户也可以阅读这里：

- `repository_analysis.md`：LLM 生成的最终仓库解析报告。
- `architecture.md`：LLM 基于中间结果生成的架构说明。
- `api_reference.md`：LLM 基于 AST routes 生成的接口文档。
- `dependencies.md`：LLM 基于 imports 生成的依赖文档。
- `modules/*.md`：LLM 基于模块级中间结果生成的模块文档。
- `index.md`：最终文档入口。

## 静态降级模式

如果没有 API Key，或你想只验证扫描/AST 流程，可以使用：

```bash
C:/Users/hynnzhang/.workbuddy/binaries/python/versions/3.13.12/python.exe -m code2doc_mvp.cli analyze examples/sample_fastapi --output out/code2doc_static --no-llm
```

这会生成 `final/` 的静态 fallback 文档，并明确标注 `Static Fallback`。

## 指定 .env 文件

```bash
C:/Users/hynnzhang/.workbuddy/binaries/python/versions/3.13.12/python.exe -m code2doc_mvp.cli analyze examples/sample_fastapi --output out/code2doc_final --env-file C:/path/to/.env
```

## API 调用

启动服务：

```bash
C:/Users/hynnzhang/.workbuddy/binaries/python/envs/default/Scripts/python.exe -m uvicorn code2doc_mvp.api:app --host 127.0.0.1 --port 8000
```

请求：

```http
POST /api/repos/analyze
Content-Type: application/json

{
  "repo_path": "./examples/sample_fastapi",
  "output_dir": "./out/code2doc_final"
}
```

可选字段：

```json
{
  "env_file": "C:/path/to/.env",
  "no_llm": false,
  "provider": "deepseek"
}
```

## 运行测试

```bash
C:/Users/hynnzhang/.workbuddy/binaries/python/versions/3.13.12/python.exe -m compileall -q code2doc_mvp
C:/Users/hynnzhang/.workbuddy/binaries/python/versions/3.13.12/python.exe -m unittest discover -s tests -v
```

## 设计文档

详见 `docs/project_documentation.md`。
