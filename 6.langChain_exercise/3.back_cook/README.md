# 私人厨师后端 (`3.back_cook`)

FastAPI + LangChain + LangGraph 实现的多模态「私人厨师」对话后端。

---

## 🚀 快速启动（仅需 4 条命令）

```bash
cd 3.back_cook
uv sync
cp .env.example .env          # Windows: Copy-Item .env.example .env
uv run uvicorn main:app --reload --port 8000
```

启动后访问：

- **API 文档（Swagger）**：http://127.0.0.1:8000/docs
- **健康检查**：http://127.0.0.1:8000/health

> Windows PowerShell 等价命令：
> ```powershell
> cd "d:\project_project_project\python-study\6.langChain_exercise\3.back_cook"
> uv sync
> Copy-Item .env.example .env -Force
> uv run uvicorn main:app --reload --port 8000
> ```

记得编辑 `.env`，把 `MINIMAX_API_KEY` 填成真实值（否则调模型会失败）。

---

## 技术栈

- Python 3.11+
- FastAPI + Uvicorn
- LangChain (`create_agent`) + LangGraph Checkpointer (SqliteSaver)
- SQLAlchemy 2.x async + aiosqlite（业务库）
- langchain-tavily（Tavily 联网搜索）
- pydantic v2

## 启动后自动完成

- `data/cook.db`（业务表）首次启动时通过 `Base.metadata.create_all` 创建
- `data/checkpoints.db`（Agent Checkpointer）首次启动时通过 `SqliteSaver.setup()` 创建

## 测试

```bash
uv run pytest -q
```

测试会自动 mock 真实 LLM / Tavily，不会消耗 API 配额。

## API 概览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/chat/stream` | SSE 流式对话（多模态：text + images） |
| GET  | `/api/v1/chat/messages?thread_id=...` | 获取历史消息 |
| DELETE | `/api/v1/chat/messages?thread_id=...` | 清空历史 |
| POST | `/api/v1/oss/sign` | OSS 上传假签名 |
| GET  | `/health` | 健康检查 |

### SSE 事件结构

```
event: token
data: {"text": "你"}

event: tool
data: {"name": "tavily_search", "args": {"query": "番茄炒蛋"}}

event: done
data: {"thread_id": "..."}
```

事件类型：`token`（增量文本）/ `tool`（工具调用）/ `done`（流结束）/ `error`（异常）。

## 目录结构

```
3.back_cook/
├── main.py                # uvicorn 入口
├── app/
│   ├── main.py            # FastAPI 工厂
│   ├── api/v1/            # 控制层
│   ├── services/          # 业务层
│   ├── repositories/      # 持久层
│   ├── schemas/           # 校验 / 数据模型
│   ├── models/            # ORM
│   ├── agents/            # LangChain Agent
│   ├── core/              # 配置 / DB / Checkpointer / LLM
│   └── common/            # 日志
└── tests/
```
