<script setup lang="ts">
import { computed } from 'vue'
import type { ChatMessage } from '../api/chat'

const props = defineProps<{ message: ChatMessage }>()

interface ParsedRecipe {
  title: string
  score?: string
  reason?: string
  url?: string
  image?: string
}

interface ParsedBlock {
  type: 'text' | 'recipe'
  text?: string
  recipe?: ParsedRecipe
}

interface Token {
  type: 'text' | 'image' | 'code' | 'newline'
  text?: string
  url?: string
  alt?: string
}

// ====================================================================
// 助手内容解析：把文本切成 text / recipe 两类 block
// ====================================================================
const blocks = computed<ParsedBlock[]>(() => {
  if (props.message.role !== 'assistant') {
    return [{ type: 'text', text: props.message.content }]
  }
  const text = props.message.content || ''
  const out: ParsedBlock[] = []
  const lines = text.split(/\r?\n/)
  let buffer: string[] = []
  let current: ParsedRecipe | null = null

  const flushBuffer = () => {
    if (buffer.length) {
      out.push({ type: 'text', text: buffer.join('\n') })
      buffer = []
    }
  }
  const flushRecipe = () => {
    if (current) {
      out.push({ type: 'recipe', recipe: current })
      current = null
    }
  }

  for (const raw of lines) {
    const line = raw.trim()
    const titleMatch = /^#{2,4}\s*(?:\d+[\.、]\s*)?(.+)$/.exec(line)
    if (titleMatch) {
      flushBuffer()
      flushRecipe()
      current = { title: titleMatch[1].trim() }
      continue
    }
    if (current) {
      const scoreMatch = /得分[:：]\s*(\d+\s*\/\s*\d+|[\d.]+)/.exec(line)
      const reasonMatch = /^(?:推荐理由|理由)[:：]\s*(.+)$/.exec(line)
      const urlMatch = /链接[:：]\s*(\S+)/.exec(line)
      const imageMatch = /图片[:：]\s*(\S+)/.exec(line)
      if (scoreMatch) current.score = scoreMatch[1]
      else if (reasonMatch) current.reason = reasonMatch[1]
      else if (urlMatch) current.url = urlMatch[1]
      else if (imageMatch) current.image = imageMatch[1]
      else if (line) {
        current.reason = current.reason
          ? `${current.reason}\n${line}`
          : line
      }
    } else {
      buffer.push(raw)
    }
  }
  flushBuffer()
  flushRecipe()
  return out
})

// 用户消息的 in-memory 图片（仅当前会话有效，不入库）
const userImages = computed<string[]>(() => {
  if (props.message.role !== 'user') return []
  return props.message.images || []
})

// ====================================================================
// 文本块 tokenize：识别 Markdown 图片、裸图片 URL、code、换行
// ====================================================================

const SAFE_IMG_EXT_RE = /\.(png|jpe?g|gif|webp|bmp|svg)(?:\?[^\s)]*)?$/i

function isSafeImageUrl(url: string): boolean {
  if (!/^https?:\/\//i.test(url)) return false
  // 去掉 query / hash 再判扩展名
  const clean = url.split('?')[0].split('#')[0]
  return SAFE_IMG_EXT_RE.test(clean)
}

function tokenize(text: string): Token[] {
  const tokens: Token[] = []
  // 1) Markdown 图片  2) inline code  3) 裸图片 URL
  const re =
    /!\[([^\]]*)\]\((https?:\/\/[^)\s]+)\)|`([^`\n]+)`|(https?:\/\/\S+\.(?:png|jpe?g|gif|webp|bmp|svg)(?:\?[^\s)]*)?)/gi
  let lastIdx = 0
  let m: RegExpExecArray | null
  while ((m = re.exec(text)) !== null) {
    if (m.index > lastIdx) {
      tokens.push({ type: 'text', text: text.slice(lastIdx, m.index) })
    }
    if (m[1] !== undefined && m[2] !== undefined) {
      tokens.push({ type: 'image', alt: m[1], url: m[2] })
    } else if (m[3] !== undefined) {
      tokens.push({ type: 'code', text: m[3] })
    } else if (m[4] !== undefined && isSafeImageUrl(m[4])) {
      tokens.push({ type: 'image', alt: '', url: m[4] })
    }
    lastIdx = re.lastIndex
  }
  if (lastIdx < text.length) {
    tokens.push({ type: 'text', text: text.slice(lastIdx) })
  }
  return tokens
}

function imgError(e: Event) {
  const el = e.target as HTMLImageElement
  el.style.display = 'none'
}
</script>

<template>
  <div class="message-content">
    <!-- 用户消息：可选 in-memory 图片 + 文本 -->
    <template v-if="message.role === 'user'">
      <div v-if="userImages.length" class="user-images">
        <img
          v-for="(img, i) in userImages"
          :key="i"
          :src="img"
          alt="用户上传图片"
        />
      </div>
      <div class="msg-text">{{ message.content }}</div>
    </template>

    <!-- 助手消息：text / recipe 块 -->
    <template v-else>
      <template v-for="(b, i) in blocks" :key="i">
        <div v-if="b.type === 'recipe' && b.recipe" class="recipe-card">
          <div class="recipe-title">
            <van-icon name="star-o" />
            <span>{{ b.recipe.title }}</span>
            <van-tag v-if="b.recipe.score" type="primary" plain>{{
              b.recipe.score
            }}</van-tag>
          </div>
          <div v-if="b.recipe.reason" class="recipe-reason">
            {{ b.recipe.reason }}
          </div>
          <div v-if="b.recipe.image" class="recipe-image">
            <img
              :src="b.recipe.image"
              :alt="b.recipe.title"
              loading="lazy"
              @error="imgError"
            />
          </div>
          <div class="recipe-links">
            <a v-if="b.recipe.url" :href="b.recipe.url" target="_blank">查看做法</a>
          </div>
        </div>
        <div v-else class="msg-text">
          <template
            v-for="(t, j) in tokenize(b.text || '')"
            :key="`${i}-${j}`"
          >
            <img
              v-if="t.type === 'image' && t.url"
              class="inline-img"
              :src="t.url"
              :alt="t.alt || ''"
              loading="lazy"
              @error="imgError"
            />
            <code v-else-if="t.type === 'code'" class="inline-code">{{ t.text }}</code>
            <span v-else class="msg-line">{{ t.text }}</span>
          </template>
        </div>
      </template>
    </template>
  </div>
</template>

<style scoped>
.message-content {
  font-size: 14px;
  line-height: 1.6;
  word-break: break-word;
}
.msg-text {
  white-space: pre-wrap;
}
.msg-text .msg-line {
  white-space: pre-wrap;
}
.msg-text :deep(code),
.msg-text .inline-code {
  background: rgba(0, 0, 0, 0.05);
  padding: 1px 4px;
  border-radius: 3px;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 0.9em;
}
.recipe-card {
  background: #fff8e1;
  border: 1px solid #ffe58f;
  border-radius: 8px;
  padding: 10px 12px;
  margin: 8px 0;
}
.recipe-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #d35400;
}
.recipe-reason {
  margin-top: 6px;
  color: #5d4037;
  white-space: pre-wrap;
}
.recipe-image {
  margin-top: 8px;
}
.recipe-image img {
  width: 100%;
  max-width: 240px;
  max-height: 180px;
  object-fit: cover;
  border-radius: 6px;
  display: block;
  background: #fafafa;
}
.recipe-links {
  margin-top: 6px;
  display: flex;
  gap: 12px;
  font-size: 13px;
}
.recipe-links a {
  color: #1989fa;
  text-decoration: none;
}

.user-images {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
}
.user-images img {
  width: 96px;
  height: 96px;
  object-fit: cover;
  border-radius: 6px;
  display: block;
  background: rgba(255, 255, 255, 0.15);
}

.msg-text .inline-img {
  display: block;
  max-width: 100%;
  max-height: 220px;
  object-fit: contain;
  border-radius: 6px;
  margin: 6px 0;
  background: #f5f5f5;
}
</style>
