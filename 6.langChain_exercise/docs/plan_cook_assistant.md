# 「私人厨师」AI 对话助手 — 实施计划

> 适用设计文档：`设计.txt`
> 工作根目录：`d:\project_project_project\python-study\6.langChain_exercise`
> 输出两个子项目：`2.front_cook/`（前端）、`3.back_cook/`（后端）

---

## 1. 功能目标

实现一个移动端 H5 形态的「私人厨师」AI 对话助手：

- 用户可上传食材图片（前端本地转 base64），也可直接输入食材清单。
- 后端调用 LangChain Agent（绑定 Tavily 联网搜索）按设计提示词生成结构化菜谱推荐。
- 多轮对话支持，Agent 通过 LangGraph Checkpointer（SqliteSaver）持久化上下文。
- 业务数据（会话、消息文本、工具调用结果）落地到 SQLite 业务表。
- 流式输出（SSE），前端实时渲染。
- 无登录，会话 ID 由前端生成并持久化。

## 2. 架构与技术栈

### 后端 `3.back_cook/`

| 类别 | 选型 |
| --- | --- |
| 运行时 | Python 3.11 |
| 包管理 | uv（pyproject.toml + uv.lock） |
| Web 框架 | FastAPI + uvicorn[standard] |
| LLM | langchain-anthropic（MiniMax Anthropic 兼容协议） |
| Agent | langchain.create_agent + langchain-tavily |
| Checkpointer | langgraph-checkpoint-sqlite（SqliteSaver） |
| ORM | SQLAlchemy 2.x async + aiosqlite |
| 数据校验 | Pydantic v2 |
| 测试 | pytest + pytest-asyncio + httpx |

目录布局：

```
3.back_cook/
├── pyproject.toml
├── .env.example
├── .gitignore
├── README.md
├── main.py                     # uvicorn 入口（指向 app.main:app）
├── data/                       # SQLite 文件目录（gitignore）
├── tests/
│   ├── conftest.py
│   ├── test_chat_messages_api.py
│   ├── test_chat_stream_api.py
│   ├── test_schemas.py
│   └── test_repositories.py
└── app/
    ├── __init__.py
    ├── main.py                 # FastAPI 应用工厂 + 路由注册 + CORS + 静态资源
    ├── core/
    │   ├── __init__.py
    │   ├── settings.py         # pydantic-settings 读 .env
    │   ├── database.py         # async engine / session / Base
    │   └── checkpointer.py     # SqliteSaver 单例工厂
    ├── common/
    │   ├── __init__.py
    │   └── logger.py           # loguru / std logging
    ├── models/
    │   ├── __init__.py
    │   └── orm.py              # ChatSession / ChatMessage ORM
    ├── schemas/
    │   ├── __init__.py
    │   ├── chat.py             # ChatRequest / ChatChunk / MessageOut / ToolCall
    │   └── oss.py              # OssSignRequest / OssSignResponse
    ├── agents/
    │   ├── __init__.py
    │   └── personal_chief.py   # 系统提示词 + create_agent + 工具 + 流式封装
    ├── repositories/
    │   ├── __init__.py
    │   ├── chat_session_repo.py
    │   └── chat_message_repo.py
    ├── services/
    │   ├── __init__.py
    │   ├── chat_service.py     # 流式生成 + 消息落库
    │   └── session_service.py  # 创建/获取/清空会话
    └── api/
        ├── __init__.py
        └── v1/
            ├── __init__.py
            ├── router.py       # APIRouter 聚合
            ├── chat.py         # /chat/stream /chat/messages
            └── oss.py          # /oss/sign（假签名）
```

### 前端 `2.front_cook/`

| 类别 | 选型 |
| --- | --- |
| 脚手架 | Vite `vue-ts` 模板 |
| 包管理 | pnpm |
| 框架 | Vue 3 + TypeScript |
| 路由 | Vue Router 4 |
| 状态 | Pinia |
| UI 库 | Vant 4 |
| HTTP | 原生 fetch + 自写 SSE 工具函数 |
| UUID | uuid v4 |

目录布局：

```
2.front_cook/
├── package.json
├── pnpm-lock.yaml
├── vite.config.ts
├── tsconfig.json
├── index.html
├── .env.example
├── README.md
└── src/
    ├── main.ts                 # Vant 注册 + Pinia + Router
    ├── App.vue
    ├── env.d.ts
    ├── router/index.ts
    ├── stores/
    │   └── chat.ts             # thread_id + 消息列表 + SSE 状态
    ├── api/
    │   ├── http.ts             # fetchEventStream 工具
    │   ├── chat.ts             # 调 /chat/stream、/chat/messages
    │   └── oss.ts              # 调 /oss/sign
    ├── utils/
    │   ├── uuid.ts
    │   └── image.ts            # File -> base64
    ├── views/
    │   └── ChatView.vue        # 单页聊天 + 历史 Drawer
    └── components/
        ├── ChatBubble.vue      # 用户/助手气泡
        ├── ChatInput.vue       # 输入框 + 图片上传
        ├── ChatHistoryDrawer.vue
        └── MessageContent.vue  # 渲染 markdown + 推荐菜谱卡片
```

## 3. 任务清单

> 任务编号 = 顺序。所有「验证」步骤需真正跑通。

### 阶段 A：后端基础（任务 1–7）

#### 任务 1 — 后端工程初始化

- 涉及文件：`3.back_cook/pyproject.toml`、`3.back_cook/.env.example`、`3.back_cook/.gitignore`、`3.back_cook/README.md`
- 步骤：
  1. 在 `3.back_cook/` 下创建 `pyproject.toml`，声明依赖：
     `fastapi`、`uvicorn[standard]`、`sqlalchemy>=2.0`、`aiosqlite`、`pydantic>=2`、`pydantic-settings`、`python-dotenv`、`langchain>=1.3`、`langchain-anthropic`、`langchain-tavily`、`langgraph`、`langgraph-checkpoint-sqlite`、`pytest`、`pytest-asyncio`、`httpx`。
  2. 复制 `1.demo/.env.example` 风格写 `3.back_cook/.env.example`，包含 `MINIMAX_MODEL_NAME`、`MINIMAX_API_URL`、`MINIMAX_API_KEY`、`DATABASE_URL`（默认 `sqlite+aiosqlite:///./data/cook.db`）、`CHECKPOINT_DB_PATH`（默认 `./data/checkpoints.db`）、`CORS_ORIGINS`（默认 `http://localhost:5173`）、`LOG_LEVEL`。
  3. `.gitignore` 忽略 `.venv/`、`data/`、`.env`、`__pycache__/`、`*.pyc`、`.pytest_cache/`。
  4. README 写运行步骤。
- 验证：在 `3.back_cook/` 目录执行 `uv sync`，退出码 0；`.venv` 生成。
- 完成标准：依赖装好，无报错。

#### 任务 2 — 配置与日志

- 涉及文件：`app/core/settings.py`、`app/common/logger.py`、`app/main.py` 占位
- 步骤：
  1. `settings.py` 使用 `pydantic_settings.BaseSettings`，从 `.env` 读上述字段，提供 `get_settings()` 单例。
  2. `logger.py` 用标准 logging，输出 JSON-ish 文本到 stdout，含时间、级别、模块、消息。
  3. `app/__init__.py`、`app/core/__init__.py`、`app/common/__init__.py` 空文件。
- 验证：`uv run python -c "from app.core.settings import get_settings; print(get_settings().minimax_api_url)"` 输出预期 URL。
- 完成标准：配置加载成功。

#### 任务 3 — 数据库与 ORM

- 涉及文件：`app/core/database.py`、`app/models/orm.py`
- 步骤：
  1. `database.py` 创建 `async_engine = create_async_engine(settings.database_url)`、`async_sessionmaker`、`Base = declarative_base()`、`get_db()` 依赖。
  2. ORM：
     - `ChatSession(thread_id: str PK, title: str nullable, created_at, updated_at)`
     - `ChatMessage(id: int autoincrement PK, thread_id: str FK, role: str, content: str, tool_calls_json: str nullable, created_at)`，`index` 在 `thread_id`。
  3. 提供 `init_db()` 异步函数 `Base.metadata.create_all`。
- 验证：写一个临时脚本 `uv run python -c "import asyncio; from app.core.database import init_db; asyncio.run(init_db())"`，文件 `data/cook.db` 生成。
- 完成标准：DB 表创建成功。

#### 任务 4 — Pydantic Schema

- 涉及文件：`app/schemas/chat.py`、`app/schemas/oss.py`
- 步骤：
  1. `ChatRequest(thread_id: str, text: str, images: list[str] = [])`，`images` 是 base64 dataURL。
  2. `ToolCall(name: str, args: dict, result: str | None = None)`。
  3. `MessageOut(id, role, content, tool_calls: list[ToolCall], created_at)`。
  4. `ChatSessionOut(thread_id, title, created_at, updated_at)`。
  5. `OssSignRequest(filename: str)`、`OssSignResponse(upload_url: str, file_url: str, expire_at: int)`。
- 验证：写 `tests/test_schemas.py`，断言：
  - `ChatRequest` 接受合法 base64。
  - 缺字段抛 ValidationError。
  - `ChatRequest` 序列化正确。
- 完成标准：`uv run pytest tests/test_schemas.py -q` 全绿。

#### 任务 5 — Checkpointer 与 Agent

- 涉及文件：`app/core/checkpointer.py`、`app/agents/personal_chief.py`
- 步骤：
  1. `checkpointer.py` 用 `SqliteSaver.from_conn_string(settings.checkpoint_db_path)`，导出 `get_checkpointer()`，并在 `main.py` 启动时调用 `checkpointer.setup()` 初始化表。
  2. `personal_chief.py`：
     - 定义 `SYSTEM_PROMPT`（直接抄设计文档那段）。
     - 实例化 `TavilySearch(max_results=5, topic="general")`。
     - 定义 `get_agent(checkpointer)`：缓存单例 `create_agent(model=config_chat_model, tools=[tavily], system_prompt=SYSTEM_PROMPT, checkpointer=checkpointer)`。
     - `config_chat_model` 复用 `1.demo/src/config/model.py` 的写法（自己复制简化版到 `app/core/llm.py`，加载 `.env`）。
  3. `config = {"configurable": {"thread_id": thread_id}}`。
  4. 提供 `astream_events(...)` 与 `ainvoke(...)` 包装方法。
- 验证：写一个 mock 测试，跳过真实 LLM：在 `tests/conftest.py` 里 monkeypatch `langchain_anthropic.ChatAnthropic` 为 fake，确保 `get_agent()` 能构建不报错（仅构造不调用）。
- 完成标准：模块导入不报错。

#### 任务 6 — 持久层 Repositories

- 涉及文件：`app/repositories/chat_session_repo.py`、`app/repositories/chat_message_repo.py`
- 步骤：
  1. `chat_session_repo.py`：`async def upsert_session(db, thread_id, title=None)`、`async def get_session(db, thread_id)`、`async def list_sessions(db, limit=50)`、`async def delete_session(db, thread_id)`、`async def touch(db, thread_id)`（更新 updated_at）。
  2. `chat_message_repo.py`：`async def create_message(db, thread_id, role, content, tool_calls=None)`、`async def list_messages(db, thread_id, limit, offset)`、`async def delete_messages(db, thread_id)`、`async def get_message_count(db, thread_id)`。
- 验证：`tests/test_repositories.py` 用 in-memory SQLite（`sqlite+aiosqlite:///:memory:`）跑 CRUD 全部断言。
- 完成标准：`uv run pytest tests/test_repositories.py -q` 全绿。

#### 阶段 B：后端业务与接口（任务 7–11）

#### 任务 7 — 业务层 Services

- 涉及文件：`app/services/session_service.py`、`app/services/chat_service.py`
- 步骤：
  1. `session_service.py`：`ensure_session(db, thread_id)`、`list_sessions_for_frontend(db)`、`clear_session(db, thread_id)`：先删 messages 再删 session。
  2. `chat_service.py`：
     - `async def stream_chat(db, request: ChatRequest) -> AsyncIterator[dict]`：
       1. 调 `ensure_session`。
       2. 构造 `HumanMessage`，content 是 `list[dict]` 形态（text + image blocks），image 用 Anthropic 的 `{"type": "image", "source": {"type": "base64", "media_type": ..., "data": ...}}`，需要把 dataURL 拆 `media_type` 和 `data`。
       3. 调 `agent.astream_events(..., version="v2")`，逐 token yield SSE dict（`event: token / tool / done`）。
       4. 流结束后把完整 messages 落库 `chat_message` 表（包括 tool_calls JSON 化）。
     - `get_history(db, thread_id) -> list[MessageOut]`。
     - `clear_history(db, thread_id) -> int`（删除条数）。
- 验证：在 `tests/test_chat_stream_api.py` mock 掉 agent，断言流式 yield 的事件结构与 DB 落库正确。
- 完成标准：服务层单测通过。

#### 任务 8 — API 路由

- 涉及文件：`app/api/v1/chat.py`、`app/api/v1/oss.py`、`app/api/v1/router.py`
- 步骤：
  1. `chat.py`：
     - `POST /chat/stream`：body 是 `ChatRequest`，返回 `StreamingResponse(media_type="text/event-stream")`，按 `f"event: {type}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"` 写入。
     - `GET /chat/messages?thread_id=...&limit=&offset=`：返回 `{thread_id, messages: [MessageOut]}`。
     - `DELETE /chat/messages?thread_id=...`：返回 `{deleted: int}`。
  2. `oss.py`：`POST /oss/sign`：返回假签名 URL（随机字符串拼成 `https://fake-oss.local/upload/{uuid}` 和 `file_url`）。
  3. `router.py` 用 `APIRouter(prefix="/api/v1")` 聚合。
- 验证：`tests/test_chat_messages_api.py`、`tests/test_chat_stream_api.py` 用 `httpx.AsyncClient` + `ASGITransport` 跑通。
- 完成标准：API 测试全绿。

#### 任务 9 — FastAPI 主应用

- 涉及文件：`app/main.py`、`main.py`
- 步骤：
  1. `app/main.py`：
     - `lifespan`：启动时 `await init_db()`、调用 `checkpointer.setup()`；关闭时 dispose engine。
     - 注册 CORS（origins 从 settings 读）。
     - `app.include_router(api_v1_router)`。
  2. 顶层 `main.py`：`from app.main import app`，无任何逻辑，方便 `uv run uvicorn main:app`。
- 验证：`uv run uvicorn main:app --port 8000` 后 `curl http://localhost:8000/api/v1/chat/messages?thread_id=test` 返回空列表。
- 完成标准：服务能起。

#### 任务 10 — 后端测试齐备

- 涉及文件：`tests/conftest.py`、上述测试文件
- 步骤：
  1. `conftest.py` 提供 `app` fixture（初始化内存 DB、注入测试 settings、覆盖 engine）。
  2. mock `langchain_anthropic.ChatAnthropic` 为 fake，避免真实调用。
  3. 提供 `fake_agent_stream` fixture，返回可控的 token/tool 序列。
- 验证：`uv run pytest -q` 全绿。
- 完成标准：所有测试通过。

#### 任务 11 — 后端 README

- 涉及文件：`3.back_cook/README.md`
- 步骤：
  1. 列出依赖安装、`.env` 配置、启动命令、API 示例 curl、测试命令。
  2. 说明 SSE 事件结构。
- 验证：人工阅读无歧义。
- 完成标准：文档完整。

### 阶段 C：前端基础（任务 12–16）

#### 任务 12 — 前端脚手架

- 涉及文件：`2.front_cook/` 下由 Vite 模板生成的所有基础文件，再做定制。
- 步骤：
  1. `pnpm create vite@latest 2.front_cook --template vue-ts`（如不可用则手动写入最小文件）。
  2. 修改 `package.json`：`name` 改为 `front_cook`、`type: module`。
  3. 添加依赖：`vant`、`pinia`、`vue-router@4`、`uuid`、`@types/uuid`（dev）。
  4. 删除模板里 `HelloWorld.vue`、`style.css` 默认样式。
- 验证：`pnpm install` 成功。
- 完成标准：依赖锁定在 `pnpm-lock.yaml`。

#### 任务 13 — 入口与全局

- 涉及文件：`src/main.ts`、`src/App.vue`、`src/router/index.ts`、`src/env.d.ts`
- 步骤：
  1. `main.ts`：注册 Vant 组件（按钮、单元格、导航栏、抽屉、加载、图标、消息提示）；`app.use(createPinia()); app.use(router); app.mount('#app')`。
  2. `router/index.ts`：单路由 `/` → `ChatView`。
  3. `App.vue`：`<router-view />` + 全局 Toast 容器。
  4. `env.d.ts`：`declare module '*.vue'`。
- 验证：`pnpm build` 成功（不要求能运行）。
- 完成标准：编译通过。

#### 任务 14 — 状态管理 + UUID

- 涉及文件：`src/stores/chat.ts`、`src/utils/uuid.ts`
- 步骤：
  1. `uuid.ts`：包装 `import { v4 } from 'uuid'`，导出 `genThreadId()`。
  2. `chat.ts`（Pinia）：
     - `threadId`：从 `localStorage` 读，没有则 `genThreadId()` 并写入。
     - `messages: Message[]`：`{id, role, content, toolCalls?, createdAt}`。
     - `isStreaming: boolean`。
     - `sessions: ChatSession[]`、`activeSessionId: string`。
     - actions：`loadHistory`、`sendMessage`（追加用户消息、设置流式、追加助手消息）、`clearHistory`（调 DELETE）、`loadSessions`、`switchSession(threadId)`。
- 验证：人工 review；后续在浏览器实际跑。
- 完成标准：store 类型完整。

#### 任务 15 — API 与 SSE 工具

- 涉及文件：`src/api/http.ts`、`src/api/chat.ts`、`src/api/oss.ts`、`src/utils/image.ts`
- 步骤：
  1. `http.ts`：`fetchEventStream(url, body, onEvent)`：用 `fetch` + `ReadableStream`，按 `\n\n` 切事件，解析 `event:` 与 `data:`，调 `onEvent(type, payload)`。处理连接错误与 abort。
  2. `chat.ts`：
     - `streamChat(threadId, text, images, callbacks)` → 调 `/api/v1/chat/stream`，callbacks 包含 `onToken/onToolCall/onDone/onError`。
     - `getHistory(threadId, limit, offset)`。
     - `deleteHistory(threadId)`。
     - `listSessions()`（可选）。
  3. `oss.ts`：`signUpload(filename)` → 调 `/api/v1/oss/sign`。
  4. `utils/image.ts`：`fileToBase64(file): Promise<string>`（用 `FileReader.readAsDataURL`），`extractDataUrl(dataUrl): {mediaType, data}`。
- 验证：在 `ChatView` 接入后再 build 检查类型。
- 完成标准：函数签名与文档一致。

#### 任务 16 — 视图组件

- 涉及文件：`src/views/ChatView.vue`、`src/components/ChatBubble.vue`、`src/components/ChatInput.vue`、`src/components/ChatHistoryDrawer.vue`、`src/components/MessageContent.vue`
- 步骤：
  1. `ChatView.vue`：
     - 顶部 `<van-nav-bar>`：标题「私人厨师」+ 右侧按钮唤起 Drawer。
     - 中间消息列表（`van-list`）。
     - 底部 `ChatInput`。
     - 监听 store 的 streaming 状态显示「AI 正在思考」。
  2. `ChatInput`：文本框 + 图片按钮（多选预览缩略图） + 发送按钮。回车发送，Shift+Enter 换行。
  3. `ChatBubble`：左右气泡；用户头像右、助手头像左。
  4. `MessageContent`：把助手 content 渲染为推荐菜谱卡片列表（按 `### 菜谱` / `**得分**` 解析，容错处理）；图片用户消息显示缩略图。
  5. `ChatHistoryDrawer`：列出 sessions（按 updated_at desc），点击切换 thread_id；底部「清空当前会话」按钮。
- 验证：`pnpm build` 通过；`pnpm dev` 启动后页面渲染正常（人工或浏览器截图）。
- 完成标准：组件可组合并编译通过。

### 阶段 D：联调与验证（任务 17–18）

#### 任务 17 — 后端启动 + 测试

- 步骤：
  1. `cd 3.back_cook && uv sync`。
  2. `uv run pytest -q`，期望全绿。
  3. 启动 `uv run uvicorn main:app --host 0.0.0.0 --port 8000`，确认 `/docs` swagger 页面可访问。
- 验证：日志无 traceback，swagger 显示三个 chat 接口 + oss/sign。
- 完成标准：服务可起、测试可跑。

#### 任务 18 — 前端构建 + 静态检查

- 步骤：
  1. `cd 2.front_cook && pnpm install`。
  2. `pnpm build`，期望无类型错误、无 ESLint 阻断。
  3. （可选）`pnpm dev` 起 dev server，确认页面加载、无控制台红错。
- 验证：build 产物在 `dist/`，文件齐全。
- 完成标准：构建成功。

## 4. 测试覆盖

- 后端 `pytest`：
  - `tests/test_schemas.py`：Pydantic 校验。
  - `tests/test_repositories.py`：CRUD 单元测试（内存 SQLite）。
  - `tests/test_chat_messages_api.py`：GET / DELETE /chat/messages。
  - `tests/test_chat_stream_api.py`：POST /chat/stream SSE 解析与 DB 落库。
  - 全程 mock LLM，不消耗真实 API。
- 前端：仅靠 `pnpm build` 做类型 + 编译检查。

## 5. 风险与备注

- langgraph-checkpoint-sqlite 与 langchain 1.x 的版本需要兼容：装包时若冲突，先固定 `langgraph>=0.2`，再让 uv 解析。
- Tavily 需要 `TAVILY_API_KEY`，复用 demo 的 `.env.example` 字段即可；未配置时降级为不调用工具（agent 仍能回答但不准）。
- SSE 跨域需要 FastAPI CORS 已放开（已在 main 配置）。
- 流式写入时前端要支持「中途断网/重连」：MVP 不实现重连，仅显示错误 toast。
- 若用户上传非图片文件，前端在选择时就拦截（MIME 白名单 image/*）。

## 6. 出口链

- 全部任务完成后，按顺序：
  1. `requesting-code-review`（可选）
  2. `verification-before-completion`
  3. `finishing-a-development-branch`
