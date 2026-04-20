<template>
  <div class="max-w-3xl mx-auto px-4 flex flex-col h-[calc(100vh-80px)]">
    <h1 class="text-2xl font-bold my-4">AI 助教</h1>

    <div class="flex-1 overflow-y-auto border border-gray-200 rounded-xl p-4 mb-2 scroll-smooth" ref="chatWindow">
      <div v-for="(msg, i) in messages" :key="i"
           :class="['mb-4 flex', msg.role === 'user' ? 'justify-end' : msg.role === 'system' ? 'justify-center' : '']">
        <div :class="[
          'max-w-[75%] px-4 py-3 rounded-lg',
          msg.role === 'user' ? 'bg-indigo-600 text-white' :
          msg.role === 'system' ? 'bg-amber-50 text-amber-800 text-sm' :
          'bg-gray-100 text-gray-800'
        ]">
          <div class="text-xs font-semibold mb-1 opacity-70">{{ msg.role === 'user' ? '你' : msg.role === 'system' ? '系统' : 'AI 助教' }}</div>
          <div class="leading-7 whitespace-pre-wrap break-words" v-html="formatContent(msg.role, msg.content)"></div>
        </div>
      </div>
      <div v-if="loading && displayText !== undefined" class="mb-4 flex">
        <div class="max-w-[75%] px-4 py-3 rounded-lg bg-gray-100 text-gray-800">
          <div class="text-xs font-semibold mb-1 opacity-70">AI 助教</div>
          <div class="leading-7 whitespace-pre-wrap break-words" v-html="formatContent('assistant', displayText)"></div>
          <span class="inline-block w-0.5 h-[1em] bg-indigo-600 ml-0.5 align-text-bottom animate-pulse"></span>
        </div>
      </div>
      <div v-if="loading && displayText === undefined" class="mb-4 flex">
        <div class="max-w-[75%] px-4 py-3 rounded-lg bg-gray-100">
          <div class="text-xs font-semibold mb-1 opacity-70">AI 助教</div>
          <div class="flex gap-1 items-center py-2">
            <span class="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.32s]"></span>
            <span class="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.16s]"></span>
            <span class="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="ragResults.length > 0" class="border border-gray-200 rounded-lg p-3 mb-2 max-h-[150px] overflow-y-auto">
      <h3 class="text-sm font-semibold mb-2">参考资料</h3>
      <div v-for="r in ragResults" :key="r.chunk_id" class="py-2 border-b border-gray-100 last:border-b-0">
        <p class="font-semibold text-xs m-0">{{ r.document_title }}</p>
        <p class="text-xs text-gray-500 m-0">{{ r.content.slice(0, 100) }}...</p>
        <a v-if="r.source_url" :href="buildVideoLink(r.source_url, r.timestamp_start)" target="_blank" class="text-xs text-indigo-600">
          跳转视频 {{ r.timestamp_start ? formatTime(r.timestamp_start) : '' }}
        </a>
      </div>
    </div>

    <form class="flex gap-2 pb-4" @submit.prevent="send">
      <input v-model="input" placeholder="输入你的问题..." :disabled="loading"
             class="flex-1 px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition" />
      <button type="submit" :disabled="loading || !input.trim()"
              class="px-5 py-2.5 rounded-lg bg-indigo-600 text-white font-semibold text-sm transition hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed">
        {{ loading ? '思考中...' : '发送' }}
      </button>
    </form>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { agentApi, type ChatMessage, type AgentChatRes } from '../api/agent'

const route = useRoute()

const messages = ref<ChatMessage[]>([])
const input = ref('')
const loading = ref(false)
const ragResults = ref<AgentChatRes['rag_results']>([])
const chatWindow = ref<HTMLElement | null>(null)

// 打字机效果相关
const displayText = ref<string | undefined>(undefined)
let typewriterTimer: ReturnType<typeof setTimeout> | null = null

const questionId = route.query.question_id ? Number(route.query.question_id) : undefined

function formatTime(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}:${s.toString().padStart(2, '0')}`
}

function buildVideoLink(url: string, timestamp: number | null): string {
  if (!timestamp) return url
  if (url.includes('bilibili.com')) return `${url}?t=${timestamp}`
  return url
}

function formatContent(_role: string, content: string): string {
  // 简单 Markdown 转换：加粗、换行、列表
  let html = content
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br>')
  return `<p>${html}</p>`
}

function scrollToBottom() {
  nextTick(() => {
    if (chatWindow.value) {
      chatWindow.value.scrollTop = chatWindow.value.scrollHeight
    }
  })
}

async function send() {
  const text = input.value.trim()
  if (!text || loading.value) return

  messages.value.push({ role: 'user', content: text })
  input.value = ''
  loading.value = true
  displayText.value = undefined
  scrollToBottom()

  try {
    const res = await agentApi.chat({
      messages: messages.value,
      question_id: questionId,
    })

    const fullReply = res.data.reply
    ragResults.value = res.data.rag_results

    // 打字机效果：逐字显示
    loading.value = false
    displayText.value = ''
    messages.value.push({ role: 'assistant', content: '' })

    let idx = 0
    function typeNext() {
      if (idx < fullReply.length) {
        displayText.value = fullReply.slice(0, idx + 1)
        // 更新 messages 中对应消息的内容
        const lastMsg = messages.value[messages.value.length - 1]
        lastMsg.content = displayText.value
        idx++
        scrollToBottom()
        // 根据剩余字数调整速度，接近结尾时稍快
        const delay = idx >= fullReply.length - 5 ? 15 : Math.random() * 25 + 8
        typewriterTimer = setTimeout(typeNext, delay)
      } else {
        displayText.value = undefined
        if (typewriterTimer) clearTimeout(typewriterTimer)
      }
    }

    // 首字延迟给出，模拟开始思考
    typewriterTimer = setTimeout(typeNext, 60)

  } catch {
    loading.value = false
    displayText.value = undefined
    if (typewriterTimer) clearTimeout(typewriterTimer)
    messages.value.push({ role: 'assistant', content: '抱歉，请求失败了，请检查网络或稍后重试。' })
    scrollToBottom()
  }
}

onMounted(() => {
  if (questionId) {
    messages.value.push({
      role: 'system',
      content: `正在针对题目 #${questionId} 进行答疑，请描述你的疑问`,
    })
  } else {
    messages.value.push({
      role: 'system',
      content: '你好！我是 AI 助教，可以解答 408 各科疑难问题，也可以帮你分析错题原因。',
    })
  }
})
</script>
