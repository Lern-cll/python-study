<script setup lang="ts">
import { ref } from 'vue'
import { fileToBase64 } from '../utils/image'
import { showToast } from 'vant'

const emit = defineEmits<{
  (e: 'send', text: string, images: string[]): void
}>()

const text = ref('')
const images = ref<string[]>([])
const fileInput = ref<HTMLInputElement | null>(null)
const sending = ref(false)

defineExpose({ sending })

async function onPickImages(e: Event) {
  const target = e.target as HTMLInputElement
  const files = Array.from(target.files || [])
  for (const f of files) {
    if (!f.type.startsWith('image/')) {
      showToast(`不支持的文件类型：${f.type}`)
      continue
    }
    try {
      const dataUrl = await fileToBase64(f)
      images.value.push(dataUrl)
    } catch (err) {
      showToast('图片读取失败')
    }
  }
  if (fileInput.value) fileInput.value.value = ''
}

function removeImage(idx: number) {
  images.value.splice(idx, 1)
}

async function doSend() {
  const t = text.value.trim()
  if (!t && images.value.length === 0) return
  sending.value = true
  try {
    emit('send', t, [...images.value])
    text.value = ''
    images.value = []
  } finally {
    // 真正置 false 由 store 决定；这里只是「按钮按下」状态
    setTimeout(() => (sending.value = false), 200)
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    void doSend()
  }
}
</script>

<template>
  <div class="input-bar">
    <div v-if="images.length" class="thumbs">
      <div v-for="(img, i) in images" :key="i" class="thumb">
        <img :src="img" alt="img" />
        <button class="remove" @click="removeImage(i)">×</button>
      </div>
    </div>
    <div class="row">
      <input
        ref="fileInput"
        type="file"
        accept="image/*"
        multiple
        hidden
        @change="onPickImages"
      />
      <button class="icon-btn" @click="fileInput?.click()" aria-label="添加图片">
        <van-icon name="photograph" size="22" />
      </button>
      <textarea
        v-model="text"
        rows="1"
        placeholder="食材或菜名…"
        @keydown="onKeydown"
      />
      <button
        class="send-btn"
        :disabled="sending"
        @click="doSend"
      >
        发送
      </button>
    </div>
  </div>
</template>

<style scoped>
.input-bar {
  background: #fff;
  border-top: 1px solid #ebedf0;
  padding: 8px;
}
.thumbs {
  display: flex;
  gap: 8px;
  padding: 4px 0 8px;
  overflow-x: auto;
}
.thumb {
  position: relative;
  width: 56px;
  height: 56px;
  flex-shrink: 0;
}
.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: 6px;
}
.thumb .remove {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 18px;
  height: 18px;
  border: 0;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  cursor: pointer;
  line-height: 16px;
  font-size: 14px;
}
.row {
  display: flex;
  align-items: flex-end;
  gap: 6px;
}
textarea {
  flex: 1;
  resize: none;
  border: 1px solid #ebedf0;
  border-radius: 8px;
  padding: 8px 10px;
  font-size: 14px;
  max-height: 120px;
  outline: none;
  font-family: inherit;
}
textarea:focus {
  border-color: #1989fa;
}
.icon-btn,
.send-btn {
  border: 0;
  background: transparent;
  cursor: pointer;
  padding: 6px 8px;
  font-size: 14px;
  color: #1989fa;
}
.send-btn {
  background: #1989fa;
  color: #fff;
  border-radius: 6px;
  padding: 6px 14px;
}
.send-btn:disabled {
  opacity: 0.6;
}
</style>
