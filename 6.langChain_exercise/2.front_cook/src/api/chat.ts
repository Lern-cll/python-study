import { fetchEventStream, type SseHandle } from './http'

const BASE = import.meta.env.VITE_API_BASE || '/api/v1'

export type Role = 'user' | 'assistant' | 'tool' | 'system'

export interface ToolCall {
  name: string
  args: Record<string, any>
  result?: string | null
}

export interface ChatMessage {
  id: number
  role: Role
  content: string
  tool_calls?: ToolCall[]
  created_at: string
  /** 仅当前会话 in-memory 有效；后端不会持久化。 */
  images?: string[]
}

export interface ChatSession {
  thread_id: string
  title: string | null
  created_at: string
  updated_at: string
}

export interface HistoryResponse {
  thread_id: string
  messages: ChatMessage[]
}

export interface ClearResponse {
  thread_id: string
  deleted: number
}

export interface StreamCallbacks {
  onToken?: (text: string) => void
  onToolCall?: (name: string, args: Record<string, any>) => void
  onDone?: () => void
  onError?: (err: Error) => void
}

/** 流式对话 */
export async function streamChat(
  threadId: string,
  text: string,
  images: string[],
  cb: StreamCallbacks,
): Promise<SseHandle> {
  return fetchEventStream(
    `${BASE}/chat/stream`,
    { thread_id: threadId, text, images },
    {
      onEvent: (event, data) => {
        if (event === 'token' && typeof data?.text === 'string') {
          cb.onToken?.(data.text)
        } else if (event === 'tool') {
          cb.onToolCall?.(data?.name ?? '', data?.args ?? {})
        } else if (event === 'done') {
          cb.onDone?.()
        } else if (event === 'error') {
          cb.onError?.(new Error(data?.message || 'unknown error'))
        }
      },
      onError: (e) => cb.onError?.(e),
      onDone: () => cb.onDone?.(),
    },
  )
}

/** 拉历史 */
export async function getHistory(
  threadId: string,
  limit?: number,
  offset?: number,
): Promise<HistoryResponse> {
  const qs = new URLSearchParams({ thread_id: threadId })
  if (limit != null) qs.set('limit', String(limit))
  if (offset != null) qs.set('offset', String(offset))
  const res = await fetch(`${BASE}/chat/messages?${qs.toString()}`)
  if (!res.ok) {
    throw new Error(`getHistory failed: ${res.status}`)
  }
  return (await res.json()) as HistoryResponse
}

/** 清空历史 */
export async function deleteHistory(threadId: string): Promise<ClearResponse> {
  const qs = new URLSearchParams({ thread_id: threadId })
  const res = await fetch(`${BASE}/chat/messages?${qs.toString()}`, {
    method: 'DELETE',
  })
  if (!res.ok) {
    throw new Error(`deleteHistory failed: ${res.status}`)
  }
  return (await res.json()) as ClearResponse
}
