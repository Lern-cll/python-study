import { v4 as uuidv4 } from 'uuid'

/** 生成会话 ID（thread_id）。 */
export function genThreadId(): string {
  return uuidv4()
}
