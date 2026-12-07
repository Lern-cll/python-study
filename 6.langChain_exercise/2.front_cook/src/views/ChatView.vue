<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { useChatStore } from '../stores/chat'
import { showToast } from 'vant'
import ChatBubble from '../components/ChatBubble.vue'
import ChatInput from '../components/ChatInput.vue'
import ChatHistoryDrawer from '../components/ChatHistoryDrawer.vue'

const chat = useChatStore()

const messageList = ref<HTMLDivElement | null>(null)
const highlightId = ref<number | null>(null)

function scrollToBottom() {
  void nextTick(() => {
    const el = messageList.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

watch(
  () => chat.messages.length,
  () => scrollToBottom(),
)
watch(
  () => chat.isStreaming,
  () => scrollToBottom(),
)

function onSend(text: string, images: string[]) {
  void chat.sendMessage(text, images)
}

function onAbort() {
  chat.abort()
  showToast('已停止生成')
}

function onJump(messageId: number) {
  void nextTick(() => {
    const root = messageList.value
    if (!root) return
    const target = root.querySelector<HTMLElement>(
      `[data-message-id="${messageId}"]`,
    )
    if (!target) {
      showToast('消息已不在当前视图')
      return
    }
    // 计算相对 messageList 容器的位置
    const listRect = root.getBoundingClientRect()
    const targetRect = target.getBoundingClientRect()
    const offset = targetRect.top - listRect.top + root.scrollTop - 16
    root.scrollTo({ top: offset, behavior: 'smooth' })
    highlightId.value = messageId
    window.setTimeout(() => {
      if (highlightId.value === messageId) highlightId.value = null
    }, 1500)
  })
}
</script>

<template>
  <div class="chat-page">
    <van-nav-bar title="私人厨师" fixed safe-area-inset-top>
      <template #left>
        <button
          class="menu-btn"
          aria-label="打开历史"
          @click="chat.drawerOpen = true"
        >
          <van-icon name="bars" size="22" />
        </button>
      </template>
      <template #right>
        <button
          v-if="chat.isStreaming"
          class="stop-btn"
          @click="onAbort"
        >
          停止
        </button>
      </template>
    </van-nav-bar>

    <div ref="messageList" class="message-list">
      <div v-if="!chat.hasMessages" class="empty">
        <div class="empty-title">👨‍🍳 你好，我是你的私人厨师</div>
        <div class="empty-desc">
          告诉我你有哪些食材，或直接上传照片，我帮你推荐菜谱。
        </div>
      </div>

      <ChatBubble
        v-for="m in chat.messages"
        :key="m.id"
        :message="m"
        :data-message-id="m.id"
        :class="{ highlight: highlightId === m.id }"
      />

      <div v-if="chat.isStreaming" class="typing">
        <van-loading size="14" /> 正在烹饪中…
      </div>
    </div>

    <div class="input-wrap">
      <ChatInput @send="onSend" />
    </div>

    <ChatHistoryDrawer @jump="onJump" />
  </div>
</template>

<style scoped>
.chat-page {
  display: flex;
  flex-direction: column;
  height: 100dvh;
  height: 100vh; /* 兜底：老浏览器 */
  background: var(--chef-bg);
  overflow: hidden;
}
.menu-btn,
.stop-btn {
  border: 0;
  background: transparent;
  padding: 6px 10px;
  font-size: 14px;
  cursor: pointer;
  min-width: 36px;
  min-height: 36px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.menu-btn:active {
  background: rgba(0, 0, 0, 0.04);
  border-radius: 4px;
}
.stop-btn {
  color: #ee0a24;
}
.message-list {
  flex: 1;
  min-height: 0; /* flex 子项允许收缩 */
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
  padding: calc(46px + env(safe-area-inset-top, 0)) 0 12px;
  box-sizing: border-box;
}
.empty {
  text-align: center;
  padding: 80px 24px;
  color: var(--chef-text-secondary);
}
.empty-title {
  font-size: 16px;
  margin-bottom: 8px;
  color: var(--chef-text-primary);
}
.empty-desc {
  font-size: 13px;
  line-height: 1.6;
}
.typing {
  margin: 4px 16px;
  color: var(--chef-text-secondary);
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.input-wrap {
  flex-shrink: 0;
  border-top: 1px solid #ebedf0;
  background: #fff;
  padding-bottom: env(safe-area-inset-bottom, 0);
}
/* Drawer 跳转高亮 */
:deep(.highlight) {
  animation: flash 1.2s ease;
  border-radius: 8px;
}
@keyframes flash {
  0% { background: #fff7d6; }
  100% { background: transparent; }
}
</style>
