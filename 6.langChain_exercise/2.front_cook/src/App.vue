<script setup lang="ts">
import { onMounted } from 'vue'
import { useChatStore } from './stores/chat'

const chat = useChatStore()

onMounted(() => {
  // 初始化时加载当前会话历史
  chat.loadHistory().catch((e) => console.error('loadHistory failed', e))
})
</script>

<template>
  <router-view />
</template>
