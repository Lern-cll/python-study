# 私人厨师前端 (`2.front_cook`)

Vue 3 + TypeScript + Vite + Vant 4 实现的多模态「私人厨师」聊天界面（移动端 H5）。

---

## 🚀 快速启动（仅需 3 条命令）

```bash
cd 2.front_cook
pnpm install
pnpm dev
```

启动后访问 **http://127.0.0.1:5173**

> Windows PowerShell 等价命令（如果你想分开执行）：
> ```powershell
> cd "d:\project_project_project\python-study\6.langChain_exercise\2.front_cook"
> pnpm install
> pnpm dev
> ```

后端默认走 Vite 代理 `http://127.0.0.1:8000`，所以请先在另一个终端启动后端（参见 `../3.back_cook/README.md`）。

---

## 技术栈

- Vue 3 + `<script setup>` + TypeScript
- Vite
- Vue Router 4
- Pinia
- Vant 4（移动端组件库）
- 原生 fetch + 自写 SSE 工具函数

## 常用脚本

```bash
pnpm dev        # 开发服务器 (http://127.0.0.1:5173)
pnpm build      # 生产构建到 dist/
pnpm preview    # 本地预览构建产物
```

## 环境变量

复制 `.env.example` 为 `.env.local`，按需修改 `VITE_API_BASE`。

```bash
cp .env.example .env.local
```

## 目录结构

```
src/
├── main.ts              # Vant 注册 / Pinia / Router
├── App.vue              # 根组件 + 初始加载历史
├── router/              # 路由（单页 /）
├── stores/chat.ts       # 状态：thread_id、消息列表、流式状态
├── api/                 # 后端调用 + SSE 工具
├── utils/               # uuid、image (base64)
├── views/ChatView.vue   # 主聊天页
└── components/          # ChatBubble / ChatInput / ChatHistoryDrawer / MessageContent
```

## 功能说明

- 进入页面自动生成 `thread_id`（UUID）并写入 `localStorage`。
- 输入框支持文字 + 图片多选（前端本地转 base64，无上传接口）。
- 发送后通过 SSE 流式接收增量 token / tool 调用事件，逐字渲染。
- 左上角 ☰ 打开历史 Drawer：列出当前会话历史，点击跳转到对应位置并高亮。
- 多模态：用户上传的图片作为 base64 随消息发给后端，后端送入 LangChain Agent。

## SSE 事件

后端推三种事件：`token`（增量文本）、`tool`（工具调用）、`done`（结束）、`error`（异常）。
