import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import {
  deleteHistory,
  getHistory,
  streamChat,
  type ChatMessage,
  type ToolCall,
} from '../api/chat'
import { genThreadId } from '../utils/uuid'
import type { SseHandle } from '../api/http'

const THREAD_KEY = 'cook_thread_id'

function getOrCreateThreadId(): string {
  let id = localStorage.getItem(THREAD_KEY)
  if (!id) {
    id = genThreadId()
    localStorage.setItem(THREAD_KEY, id)
  }
  return id
}

export const useChatStore = defineStore('chat', () => {
  const threadId = ref<string>(getOrCreateThreadId())
  const messages = ref<ChatMessage[]>([])
  const isStreaming = ref<boolean>(false)
  const drawerOpen = ref<boolean>(false)
  const error = ref<string | null>(null)

  const hasMessages = computed(() => messages.value.length > 0)

  let currentHandle: SseHandle | null = null

  function ensureThreadId(): string {
    // 兜底：万一 ref 被外部清空
    if (!threadId.value) {
      threadId.value = getOrCreateThreadId()
    }
    return threadId.value
  }

  function newSession() {
    if (currentHandle) {
      currentHandle.abort()
      currentHandle = null
    }
    isStreaming.value = false
    messages.value = []
    const id = genThreadId()
    threadId.value = id
    localStorage.setItem(THREAD_KEY, id)
  }

  function switchSession(id: string) {
    if (id === threadId.value) {
      drawerOpen.value = false
      return
    }
    if (currentHandle) {
      currentHandle.abort()
      currentHandle = null
    }
    isStreaming.value = false
    threadId.value = id
    localStorage.setItem(THREAD_KEY, id)
    drawerOpen.value = false
    void loadHistory()
  }

  async function loadHistory() {
    try {
      const id = ensureThreadId()
      const r = await getHistory(id)
      messages.value = r.messages
    } catch (e: any) {
      error.value = e?.message || String(e)
    }
  }

  async function sendMessage(text: string, images: string[]) {
    const id = ensureThreadId()
    const trimmedText = text.trim()
    if (!trimmedText && images.length === 0) return
    if (isStreaming.value) return

    error.value = null

    // 1. 追加用户消息（乐观）
    const userMsg: ChatMessage = {
      id: -Date.now(),
      role: 'user',
      content: trimmedText,
      created_at: new Date().toISOString(),
    }
    messages.value.push(userMsg)

    // 2. 准备助手占位消息
    const assistantId = -Date.now() - 1
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: 'assistant',
      content: '',
      tool_calls: [],
      created_at: new Date().toISOString(),
    }
    messages.value.push(assistantMsg)

    isStreaming.value = true

    currentHandle = await streamChat(id, trimmedText, images, {
      onToken: (t) => {
        const m = messages.value.find((x) => x.id === assistantId)
        if (m) m.content += t
      },
      onToolCall: (name, args) => {
        const m = messages.value.find((x) => x.id === assistantId)
        if (!m) return
        if (!m.tool_calls) m.tool_calls = []
        m.tool_calls.push({ name, args } as ToolCall)
      },
      onDone: () => {
        isStreaming.value = false
        currentHandle = null
        // 不再 loadHistory：保持内存中用户消息的 images / tool_calls 等附加信息
        // 真正的 ID/时间 由用户主动刷新或切会话时再同步
      },
      onError: (e) => {
        isStreaming.value = false
        currentHandle = null
        error.value = e.message
      },
    })
  }

  function abort() {
    if (currentHandle) {
      currentHandle.abort()
      currentHandle = null
    }
    isStreaming.value = false
  }

  async function clearHistory() {
    const id = ensureThreadId()
    try {
      await deleteHistory(id)
      messages.value = []
    } catch (e: any) {
      error.value = e?.message || String(e)
    }
  }

  return {
    threadId,
    messages,
    isStreaming,
    drawerOpen,
    error,
    hasMessages,
    newSession,
    switchSession,
    loadHistory,
    sendMessage,
    abort,
    clearHistory,
  }
})
