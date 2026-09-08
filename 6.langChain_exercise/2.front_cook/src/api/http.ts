/** 原生 fetch + ReadableStream 实现 SSE 客户端。 */

export type SseHandlers = {
  onEvent?: (event: string, data: any) => void
  onError?: (err: Error) => void
  onDone?: () => void
}

export interface SseHandle {
  abort: () => void
}

/**
 * 以 POST + JSON body 发起 SSE 请求，逐事件回调。
 */
export async function fetchEventStream(
  url: string,
  body: unknown,
  handlers: SseHandlers,
): Promise<SseHandle> {
  const controller = new AbortController()

  const run = async () => {
    try {
      const res = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'text/event-stream',
        },
        body: JSON.stringify(body),
        signal: controller.signal,
      })

      if (!res.ok || !res.body) {
        const text = await res.text().catch(() => '')
        handlers.onError?.(
          new Error(`HTTP ${res.status}: ${text || res.statusText}`),
        )
        return
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        // 按 \n\n 切事件
        let idx: number
        while ((idx = buffer.indexOf('\n\n')) >= 0) {
          const rawEvent = buffer.slice(0, idx)
          buffer = buffer.slice(idx + 2)
          parseAndDispatch(rawEvent, handlers)
        }
      }
      handlers.onDone?.()
    } catch (e: any) {
      if (e?.name === 'AbortError') return
      handlers.onError?.(e instanceof Error ? e : new Error(String(e)))
    }
  }

  void run()

  return {
    abort: () => controller.abort(),
  }
}

function parseAndDispatch(raw: string, handlers: SseHandlers) {
  let event = 'message'
  const dataLines: string[] = []
  for (const line of raw.split('\n')) {
    if (line.startsWith('event:')) {
      event = line.slice(6).trim()
    } else if (line.startsWith('data:')) {
      dataLines.push(line.slice(5).trim())
    }
  }
  const dataStr = dataLines.join('\n')
  if (!dataStr) return
  let data: any = dataStr
  try {
    data = JSON.parse(dataStr)
  } catch {
    /* keep as string */
  }
  handlers.onEvent?.(event, data)
}
