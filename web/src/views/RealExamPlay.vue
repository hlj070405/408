<template>
  <div class="max-w-3xl mx-auto px-4 sm:px-6 py-8">
    <div class="flex justify-between items-center mb-5 flex-wrap gap-2">
      <router-link :to="{ name: 'RealExamYear', params: { year } }" class="text-sm text-gray-400 no-underline hover:text-indigo-600 hover:no-underline">&larr; {{ year }} 年题目</router-link>
      <div class="flex items-center gap-3">
        <button
          class="bg-white border border-gray-200 px-3 py-1.5 rounded-md text-sm text-gray-600 cursor-pointer transition hover:border-indigo-400 hover:text-indigo-600 disabled:opacity-40 disabled:cursor-not-allowed"
          :disabled="!prevNumber" @click="goto(prevNumber!)">&larr; 上一题</button>
        <span class="text-sm text-indigo-600 font-semibold">{{ year }} · 第 {{ qNumber }} 题</span>
        <button
          class="bg-white border border-gray-200 px-3 py-1.5 rounded-md text-sm text-gray-600 cursor-pointer transition hover:border-indigo-400 hover:text-indigo-600 disabled:opacity-40 disabled:cursor-not-allowed"
          :disabled="!nextNumber" @click="goto(nextNumber!)">下一题 &rarr;</button>
      </div>
    </div>

    <div v-if="loading" class="text-center text-gray-400 py-12">加载中…</div>
    <div v-else-if="!q" class="text-center text-gray-400 py-12">题目不存在</div>

    <div v-else class="bg-white border border-gray-200 rounded-xl p-6 sm:p-7 shadow-sm" ref="cardRef">
      <!-- 标签 -->
      <div class="flex gap-1.5 flex-wrap mb-4">
        <span :class="['text-[0.7rem] px-2 py-0.5 rounded-full', subjectChipClass[q.subject] || 'bg-gray-100 text-gray-500']">
          {{ SUBJECT_LABEL[q.subject] || q.subject }}
        </span>
        <span class="text-[0.7rem] px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">{{ q.type === 'single_choice' ? '单选题' : '综合题' }}</span>
        <span v-if="q.score" class="text-[0.7rem] px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">{{ q.score }} 分</span>
        <span v-if="q.has_image" class="text-[0.7rem] px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">含图</span>
        <span v-if="q.needs_review" class="text-[0.7rem] px-2 py-0.5 rounded-full bg-red-100 text-red-800">待人工校对</span>
      </div>

      <!-- 题干 -->
      <div class="text-base leading-7 text-gray-800 mb-5 whitespace-pre-wrap break-words" v-html="renderedStem"></div>

      <!-- 选项 -->
      <div v-if="isChoice" class="flex flex-col gap-2 mb-4">
        <button
          v-for="(text, key) in q.options"
          :key="key"
          :disabled="submitted"
          :class="[
            'flex gap-3 items-start px-4 py-3 border rounded-lg bg-white text-left cursor-pointer transition-all w-full font-[inherit] text-inherit',
            optionClass(key as string)
          ]"
          @click="select(key as string)"
        >
          <span :class="['font-bold w-6 shrink-0', optionKeyColor(key as string)]">{{ key }}</span>
          <span class="flex-1" v-html="renderOption(text)"></span>
        </button>
      </div>

      <!-- 综合题提示 -->
      <div v-else-if="q.type === 'comprehensive'" class="p-4 bg-amber-50 rounded-lg text-amber-800 text-sm mb-4">
        本题为综合应用题，暂不支持在线作答。请在纸上作答后查看解析。
      </div>

      <!-- 操作按钮 -->
      <div class="flex gap-3 mt-2">
        <button
          v-if="isChoice && !submitted"
          :disabled="!selected"
          class="px-6 py-2 rounded-lg bg-indigo-600 text-white font-semibold text-sm transition hover:bg-indigo-700 disabled:opacity-40 disabled:cursor-not-allowed"
          @click="submit"
        >提交</button>
        <button v-if="submitted" class="px-6 py-2 rounded-lg bg-gray-100 text-gray-700 font-semibold text-sm transition hover:bg-gray-200" @click="reset">重做</button>
      </div>

      <!-- 判题反馈 -->
      <div v-if="submitted && isChoice" :class="[
        'mt-4 px-4 py-3 rounded-lg text-sm',
        isCorrect ? 'bg-green-50 text-green-800 border border-green-200' : 'bg-red-50 text-red-800 border border-red-200'
      ]">
        <template v-if="q.correct_answer">
          <strong>{{ isCorrect ? '✓ 回答正确' : '✗ 回答错误' }}</strong>
          <span class="ml-3">正确答案：{{ q.correct_answer }}</span>
        </template>
        <template v-else>
          <strong>已提交</strong>
          <span class="ml-3">该题标准答案尚未录入，无法判题</span>
        </template>
      </div>

      <!-- 参考/提示 -->
      <details v-if="q.reference_answer || q.explanation_hint" class="mt-4 p-4 bg-gray-50 rounded-lg text-sm">
        <summary class="cursor-pointer text-indigo-600 font-semibold">参考/提示</summary>
        <div v-if="q.reference_answer" class="mt-3">
          <div class="text-xs text-gray-400 mb-1">参考答案要点</div>
          <div v-html="renderMarkdown(q.reference_answer)"></div>
        </div>
        <div v-if="q.explanation_hint" class="mt-3">
          <div class="text-xs text-gray-400 mb-1">解析提示</div>
          <div v-html="renderMarkdown(q.explanation_hint)"></div>
        </div>
      </details>

      <!-- 校对提示 -->
      <div v-if="q.needs_review && q.review_reasons.length" class="mt-4 p-4 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-900">
        <div class="font-bold mb-1">⚠️ 该题存在待人工校对项</div>
        <ul class="m-0 pl-5">
          <li v-for="(r, i) in q.review_reasons" :key="i">{{ r }}</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { realExamApi, SUBJECT_LABEL, type QuestionFull } from '../api/real_exam'
import { renderMath } from '../utils/katex'

const route = useRoute()
const router = useRouter()

const year = computed(() => Number(route.params.year))
const qNumber = computed(() => String(route.params.number))

const q = ref<QuestionFull | null>(null)
const loading = ref(false)
const selected = ref<string>('')
const submitted = ref(false)
const cardRef = ref<HTMLElement | null>(null)

const subjectChipClass: Record<string, string> = {
  ds: 'bg-lime-100 text-lime-800',
  co: 'bg-blue-100 text-blue-800',
  os: 'bg-amber-100 text-amber-800',
  cn: 'bg-pink-100 text-pink-800',
}

const isChoice = computed(() => q.value?.type === 'single_choice')
const isCorrect = computed(() =>
  !!(q.value?.correct_answer && selected.value === q.value.correct_answer)
)

const prevNumber = computed(() => {
  const n = parseInt(qNumber.value, 10)
  if (isNaN(n) || n <= 1) return null
  return String(n - 1).padStart(2, '0')
})

const nextNumber = computed(() => {
  const n = parseInt(qNumber.value, 10)
  if (isNaN(n) || n >= 47) return null
  return String(n + 1).padStart(2, '0')
})

function renderMarkdown(text: string): string {
  return escapeHtml(text).replace(/\n/g, '<br>')
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

const renderedStem = computed(() => (q.value ? renderMarkdown(q.value.stem) : ''))

function renderOption(text: string): string {
  return renderMarkdown(text)
}

function optionClass(key: string): string {
  if (!submitted.value) return selected.value === key ? 'border-indigo-500 bg-indigo-50' : 'border-gray-200 hover:border-indigo-400 hover:bg-indigo-50/30'
  const correct = q.value?.correct_answer
  if (correct && key === correct) return 'border-green-500 bg-green-50'
  if (selected.value === key && correct && key !== correct) return 'border-red-500 bg-red-50'
  if (selected.value === key) return 'border-indigo-500 bg-indigo-50'
  return 'border-gray-200'
}

function optionKeyColor(key: string): string {
  if (!submitted.value) return 'text-indigo-600'
  const correct = q.value?.correct_answer
  if (correct && key === correct) return 'text-green-600'
  if (selected.value === key && correct && key !== correct) return 'text-red-600'
  return 'text-indigo-600'
}

function select(key: string) {
  if (submitted.value) return
  selected.value = key
}

function submit() {
  if (!selected.value) return
  submitted.value = true
}

function reset() {
  submitted.value = false
  selected.value = ''
}

function goto(n: string) {
  router.push({ name: 'RealExamPlay', params: { year: year.value, number: n } })
}

async function load() {
  loading.value = true
  submitted.value = false
  selected.value = ''
  try {
    const res = await realExamApi.getQuestion(year.value, qNumber.value)
    q.value = res.data
  } catch {
    q.value = null
  } finally {
    loading.value = false
    await nextTick()
    if (cardRef.value) renderMath(cardRef.value)
  }
}

onMounted(load)
watch([year, qNumber], load)
</script>
