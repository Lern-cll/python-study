<script setup lang="ts">
import { computed, nextTick } from 'vue'
import { useChatStore } from '../stores/chat'
import { showConfirmDialog } from 'vant'
import type { ChatMessage } from '../api/chat'

const emit = defineEmits<{
  (e: 'jump', messageId: number): void
}>()

const chat = useChatStore()

const sortedMessages = computed<ChatMessage[]>(() =>
  [...chat.messages].sort((a, b) => a.id - b.id),
)

function shortContent(s: string, max = 36): string {
  const oneLine = s.replace(/\s+/g, ' ').trim()
  return oneLine.length > max ? `${oneLine.slice(0, max)}…` : oneLine
}

function fmtTime(s: string): string {
  try {
    const d = new Date(s)
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  } catch {
    return ''
  }
}

function roleLabel(role: string): string {
  if (role === 'user') return '我'
  if (role === 'assistant') return '厨师'
  if (role === 'tool') return '工具'
  return role
}

function onItemClick(m: ChatMessage) {
  chat.drawerOpen = false
  // 等 popup 关闭动画结束后再跳转
  void nextTick(() => emit('jump', m.id))
}

function onNew() {
  chat.newSession()
  chat.drawerOpen = false
}

async function onClear() {
  try {
    await showConfirmDialog({
      title: '清空当前会话',
      message: '确认清空？此操作不可恢复。',
    })
  } catch {
    return
  }
  await chat.clearHistory()
}

function reload() {
  void chat.loadHistory()
}
</script>

<template>
  <van-popup
    v-model:show="chat.drawerOpen"
    position="left"
    :style="{ width: '80%', maxWidth: '320px', height: '100%' }"
    :close-on-click-overlay="true"
    :safe-area-inset-top="true"
  >
    <div class="drawer">
      <div class="head">
        <div class="title">历史消息</div>
        <div class="head-actions">
          <button class="head-btn" @click="reload">刷新</button>
        </div>
      </div>

      <div class="list">
        <div v-if="!sortedMessages.length" class="empty">
          暂无消息，发条消息试试～
        </div>

        <div
          v-for="m in sortedMessages"
          :key="m.id"
          class="item"
          :class="`role-${m.role}`"
          @click="onItemClick(m)"
        >
          <div class="item-head">
            <span class="role">{{ roleLabel(m.role) }}</span>
            <span class="time">{{ fmtTime(m.created_at) }}</span>
          </div>
          <div class="item-body">
            {{ m.content ? shortContent(m.content) : (m.tool_calls?.length ? '🔧 调用工具' : '（空消息）') }}
          </div>
        </div>
      </div>

      <div class="foot">
        <button class="primary" @click="onNew">+ 新建会话</button>
        <button class="danger" @click="onClear">清空当前会话</button>
      </div>
    </div>
  </van-popup>
</template>

<style scoped>
.drawer {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #fff;
}
.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid #ebedf0;
}
.title {
  font-size: 16px;
  font-weight: 600;
  color: var(--chef-text-primary);
}
.head-btn {
  border: 0;
  background: transparent;
  color: #1989fa;
  font-size: 13px;
  padding: 4px 8px;
  cursor: pointer;
}
.list {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
}
.empty {
  padding: 40px 16px;
  text-align: center;
  color: var(--chef-text-secondary);
  font-size: 13px;
}
.item {
  padding: 10px 16px;
  border-bottom: 1px solid #f5f5f5;
  cursor: pointer;
  transition: background 0.15s;
}
.item:active {
  background: #f2f8ff;
}
.item-head {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--chef-text-secondary);
  margin-bottom: 4px;
}
.item-head .role {
  font-weight: 600;
}
.item.role-user .item-head .role {
  color: #1989fa;
}
.item.role-assistant .item-head .role {
  color: #16a34a;
}
.item-body {
  font-size: 13px;
  color: var(--chef-text-primary);
  line-height: 1.5;
  word-break: break-word;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.foot {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 16px;
  border-top: 1px solid #ebedf0;
  background: #fafafa;
}
.foot button {
  border: 0;
  border-radius: 6px;
  padding: 10px;
  font-size: 14px;
  cursor: pointer;
}
.foot button.primary {
  background: #1989fa;
  color: #fff;
}
.foot button.danger {
  background: #fff;
  color: #ee0a24;
  border: 1px solid #ee0a24;
}
</style>
