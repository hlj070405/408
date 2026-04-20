<template>
  <div class="max-w-3xl mx-auto px-4 py-8">
    <h1 class="text-2xl font-bold mb-5">题库</h1>

    <div class="flex gap-2 flex-wrap mb-6">
      <select v-model="filter.subject"
              class="px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent">
        <option value="">全部科目</option>
        <option value="ds">数据结构</option>
        <option value="co">计算机组成原理</option>
        <option value="os">操作系统</option>
        <option value="cn">计算机网络</option>
      </select>
      <select v-model="filter.source"
              class="px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent">
        <option value="">全部来源</option>
        <option value="real_exam">历年真题</option>
        <option value="mock">模拟题</option>
      </select>
      <select v-model="filter.question_type"
              class="px-3 py-2 border border-gray-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent">
        <option value="">全部题型</option>
        <option value="single_choice">单选题</option>
        <option value="multi_choice">多选题</option>
        <option value="fill_blank">填空题</option>
        <option value="short_answer">简答题</option>
        <option value="algorithm">算法设计题</option>
      </select>
      <button class="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-semibold transition hover:bg-indigo-700" @click="search">搜索</button>
    </div>

    <div v-if="quizStore.loading" class="text-center text-gray-400 py-8">加载中...</div>

    <div v-else class="flex flex-col gap-3">
      <div
        v-for="q in quizStore.questions"
        :key="q.id"
        class="border border-gray-200 rounded-lg p-4 cursor-pointer bg-white transition-all hover:border-indigo-400 hover:shadow-sm"
        @click="$router.push(`/quiz/${q.id}`)"
      >
        <div class="flex gap-2 items-center mb-2 flex-wrap">
          <span class="text-xs px-2 py-0.5 rounded bg-indigo-100 text-indigo-800">{{ subjectLabel(q.subject) }}</span>
          <span class="text-xs px-2 py-0.5 rounded bg-amber-100 text-amber-800">{{ typeLabel(q.question_type) }}</span>
          <span v-if="q.year" class="text-xs px-2 py-0.5 rounded bg-green-100 text-green-800">{{ q.year }}年真题</span>
          <span class="ml-auto text-xs text-gray-400">难度 {{ (q.difficulty * 100).toFixed(0) }}%</span>
        </div>
        <p class="text-gray-700 text-sm leading-relaxed m-0">{{ q.content.slice(0, 120) }}{{ q.content.length > 120 ? '...' : '' }}</p>
      </div>

      <p v-if="quizStore.questions.length === 0" class="text-center text-gray-400 py-8">暂无题目</p>
    </div>

    <div v-if="quizStore.total > 0" class="flex justify-center items-center gap-4 mt-6">
      <button :disabled="filter.page <= 1" @click="filter.page--; search()"
              class="px-3 py-1.5 border border-gray-300 rounded-md bg-white text-sm cursor-pointer disabled:opacity-40 disabled:cursor-default transition hover:border-indigo-400">上一页</button>
      <span class="text-sm text-gray-500">第 {{ filter.page }} 页 / 共 {{ Math.ceil(quizStore.total / filter.page_size) }} 页</span>
      <button :disabled="filter.page * filter.page_size >= quizStore.total" @click="filter.page++; search()"
              class="px-3 py-1.5 border border-gray-300 rounded-md bg-white text-sm cursor-pointer disabled:opacity-40 disabled:cursor-default transition hover:border-indigo-400">下一页</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useQuizStore } from '../stores/quiz'

const route = useRoute()
const router = useRouter()
const quizStore = useQuizStore()

const filter = reactive({
  subject: (route.query.subject as string) || '',
  source: (route.query.source as string) || '',
  question_type: (route.query.type as string) || '',
  page: Number(route.query.page) || 1,
  page_size: 20,
})

function search() {
  quizStore.loadQuestions({
    subject: filter.subject || undefined,
    source: filter.source || undefined,
    question_type: filter.question_type || undefined,
    page: filter.page,
    page_size: filter.page_size,
  })
  // 将筛选条件同步到 URL query（刷新页面可恢复）
  router.replace({
    query: {
      ...(filter.subject && { subject: filter.subject }),
      ...(filter.source && { source: filter.source }),
      ...(filter.question_type && { type: filter.question_type }),
      ...(filter.page > 1 && { page: String(filter.page) }),
    },
  })
}

watch(() => filter.subject, () => { filter.page = 1; search() })
watch(() => filter.source, () => { filter.page = 1; search() })
watch(() => filter.question_type, () => { filter.page = 1; search() })

const subjectLabel = (s: string) => ({ ds: '数据结构', co: '计组', os: '操作系统', cn: '计网' }[s] || s)
const typeLabel = (t: string) => ({
  single_choice: '单选', multi_choice: '多选', fill_blank: '填空',
  short_answer: '简答', algorithm: '算法',
}[t] || t)

onMounted(search)
</script>
