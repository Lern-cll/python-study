<script setup lang="ts">
import { computed, ref } from 'vue'
import type { ChatMessage } from '../api/chat'
import MessageContent from './MessageContent.vue'

const props = defineProps<{ message: ChatMessage }>()

const toolCalls = computed(() => props.message.tool_calls ?? [])
const showTools = ref(false)

function formatArgs(args: Record<string, any>): string {
  try {
    return JSON.stringify(args, null, 2)
  } catch {
    return String(args)
  }
}
</script>

<template>
  <div class="bubble-row" :class="`role-${message.role}`">
    <div class="avatar">
      <van-icon :name="message.role === 'user' ? 'user-o' : 'manager-o'" size="20" />
    </div>
    <div class="bubble">
      <MessageContent :message="message" />
      <div
        v-if="toolCalls.length"
        class="tools-summary"
        :class="{ open: showTools }"
        @click="showTools = !showTools"
      >
        <van-icon name="search" size="14" />
        <span class="tools-summary-text">
          调用了 <b>{{ toolCalls.length }}</b> 次工具
        </span>
        <van-icon
          :name="showTools ? 'arrow-up' : 'arrow-down'"
          size="12"
          class="tools-summary-arrow"
        />
        <div v-if="showTools" class="tools-list" @click.stop>
          <div v-for="(tc, idx) in toolCalls" :key="idx" class="tools-item">
            <div class="tools-item-head">
              <van-tag plain type="primary" size="medium">{{ tc.name }}</van-tag>
              <span class="tools-item-index">#{{ idx + 1 }}</span>
            </div>
            <pre v-if="tc.args && Object.keys(tc.args).length" class="tools-item-args">{{
              formatArgs(tc.args)
            }}</pre>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.bubble-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin: 10px 12px;
}
.bubble-row.role-user {
  flex-direction: row-reverse;
}
.bubble-row.role-user .bubble {
  background: var(--chef-bubble-user);
  color: #fff;
  border-top-right-radius: 4px;
}
.bubble-row.role-user .msg-text :deep(code) {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}
.bubble-row.role-assistant .bubble {
  background: var(--chef-bubble-assistant);
  color: var(--chef-text-primary);
  border-top-left-radius: 4px;
}
.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}
.bubble {
  max-width: calc(100% - 56px);
  padding: 10px 12px;
  border-radius: 12px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
}
.tools-summary {
  margin-top: 8px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(25, 137, 250, 0.08);
  color: #1989fa;
  font-size: 12px;
  cursor: pointer;
  user-select: none;
  position: relative;
}
.tools-summary.open {
  border-radius: 8px;
}
.tools-summary-text b {
  margin: 0 2px;
  color: #0e62d3;
}
.tools-summary-arrow {
  margin-left: 2px;
  transition: transform 0.15s ease;
}
.tools-list {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  min-width: 220px;
  max-width: 320px;
  max-height: 260px;
  overflow-y: auto;
  background: #ffffff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 6px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  z-index: 5;
  cursor: default;
  text-align: left;
}
.tools-item {
  padding: 6px 8px;
  border-radius: 6px;
  background: #f7f8fa;
  margin-bottom: 4px;
}
.tools-item:last-child {
  margin-bottom: 0;
}
.tools-item-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}
.tools-item-index {
  font-size: 11px;
  color: #969799;
}
.tools-item-args {
  margin: 6px 0 0;
  padding: 6px 8px;
  background: #fafafa;
  border-radius: 4px;
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 11px;
  color: #323233;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 120px;
  overflow: auto;
}
.role-user .tools-summary {
  background: rgba(255, 255, 255, 0.18);
  color: #fff;
}
.role-user .tools-summary-text b {
  color: #fff;
}
</style>
