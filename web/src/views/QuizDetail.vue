<template>
  <div class="max-w-2xl mx-auto px-4 py-8">
    <div v-if="quizStore.loading" class="text-center text-gray-400 py-8">加载中...</div>

    <template v-else-if="q">
      <div class="flex gap-2 items-center mb-4 flex-wrap">
        <span class="text-xs px-2 py-0.5 rounded bg-indigo-100 text-indigo-800">{{ subjectLabel(q.subject) }}</span>
        <span class="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-800">{{ typeLabel(q.question_type) }}</span>
        <span v-if="q.year" class="text-xs px-2 py-0.5 rounded bg-green-100 text-green-800">{{ q.year }}年真题</span>
        <span class="text-sm text-gray-500">{{ q.score }}分</span>
        <span class="text-sm text-gray-400">难度 {{ (q.difficulty * 100).toFixed(0) }}%</span>
      </div>

      <div class="text-lg leading-7 mb-6" v-html="q.content"></div>

      <!-- 选择题 -->
      <div v-if="q.options && (q.question_type === 'single_choice' || q.question_type === 'multi_choice')" class="flex flex-col gap-2 mb-6">
        <div
          v-for="(text, key) in q.options"
          :key="key"
          :class="[
            'flex gap-3 px-4 py-3 border rounded-lg cursor-pointer transition-all',
            submitted && key === result?.correct_answer ? 'border-green-500 bg-green-50' :
            submitted && selectedAnswer === key && !result?.is_correct ? 'border-red-500 bg-red-50' :
            selectedAnswer === key ? 'border-indigo-500 bg-indigo-50' :
            'border-gray-200 hover:border-indigo-400'
          ]"
          @click="!submitted && (selectedAnswer = key as string)"
        >
          <span class="font-bold text-indigo-600 min-w-[1.5rem]">{{ key }}</span>
          <span>{{ text }}</span>
        </div>
      </div>

      <!-- 其他题型 -->
      <div v-else class="mb-6">
        <textarea v-model="selectedAnswer" :disabled="submitted" rows="4" placeholder="请输入你的答案..."
                  class="w-full px-4 py-3 border border-gray-300 rounded-lg resize-y text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent" />
      </div>

      <div class="flex gap-2 mb-6">
        <button v-if="!submitted" @click="submit" :disabled="!selectedAnswer"
                class="px-5 py-2 rounded-lg bg-indigo-600 text-white font-semibold text-sm transition hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed">提交答案</button>
        <button v-else @click="askAI"
                class="px-5 py-2 rounded-lg bg-gray-100 text-gray-700 font-semibold text-sm transition hover:bg-gray-200">AI 解析</button>
        <button @click="$router.back()"
                class="px-5 py-2 rounded-lg bg-gray-100 text-gray-700 font-semibold text-sm transition hover:bg-gray-200">返回列表</button>
      </div>

      <!-- 结果 -->
      <div v-if="submitted && result" :class="[
        'p-4 rounded-lg',
        result.is_correct ? 'bg-green-50 border border-green-300' : 'bg-red-50 border border-red-300'
      ]">
        <p class="m-0 mb-1"><strong>{{ result.is_correct ? '回答正确!' : '回答错误' }}</strong></p>
        <p class="m-0">正确答案：{{ result.correct_answer }}</p>
        <div v-if="result.explanation" class="mt-3 pt-3 border-t border-black/10">
          <h4 class="text-sm font-semibold mb-1">解析</h4>
          <p class="m-0 text-sm">{{ result.explanation }}</p>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQuizStore } from '../stores/quiz'
import type { SubmitAnswerRes } from '../api/quiz'

const route = useRoute()
const router = useRouter()
const quizStore = useQuizStore()

const selectedAnswer = ref('')
const submitted = ref(false)
const result = ref<SubmitAnswerRes | null>(null)
const startTime = ref(Date.now())

const q = computed(() => quizStore.currentQuestion)

const subjectLabel = (s: string) => ({ ds: '数据结构', co: '计组', os: '操作系统', cn: '计网' }[s] || s)
const typeLabel = (t: string) => ({
  single_choice: '单选', multi_choice: '多选', fill_blank: '填空',
  short_answer: '简答', algorithm: '算法',
}[t] || t)

async function submit() {
  if (!q.value || !selectedAnswer.value) return
  const timeSec = Math.round((Date.now() - startTime.value) / 1000)
  result.value = await quizStore.submitAnswer(q.value.id, selectedAnswer.value, timeSec)
  submitted.value = true
}

function askAI() {
  router.push({ path: '/ai-chat', query: { question_id: q.value?.id } })
}

onMounted(() => {
  const id = Number(route.params.id)
  quizStore.loadQuestion(id)
  startTime.value = Date.now()
})
</script>
