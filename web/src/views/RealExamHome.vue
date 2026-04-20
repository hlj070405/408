<template>
  <div class="max-w-4xl mx-auto px-4 sm:px-6 py-8">
    <div class="mb-6">
      <h1 class="text-2xl font-bold mb-1">408 历年真题</h1>
      <p class="text-sm text-gray-400">2016-2025 · 共 {{ totalQuestions }} 题</p>
    </div>

    <div v-if="loading" class="text-center text-gray-400 py-12">加载中…</div>
    <div v-else-if="years.length === 0" class="text-center text-gray-400 py-12">暂无数据</div>

    <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      <router-link
        v-for="y in years"
        :key="y.year"
        :to="{ name: 'RealExamYear', params: { year: y.year } }"
        class="border border-gray-200 rounded-xl p-5 bg-white no-underline text-inherit flex flex-col gap-2 transition-all hover:border-indigo-400 hover:shadow-md hover:-translate-y-0.5 hover:no-underline"
      >
        <div class="text-3xl font-bold text-indigo-600 leading-none">{{ y.year }}</div>
        <div class="text-xs text-gray-400 flex gap-1.5 items-center">
          <span>{{ y.question_count }} 题</span>
          <span class="text-gray-200">·</span>
          <span>{{ y.answered_count }}/{{ y.question_count }} 已录答案</span>
        </div>
        <div class="flex flex-wrap gap-1.5 mt-1">
          <span v-for="(cnt, code) in y.subjects" :key="code"
                :class="['text-[0.7rem] px-2 py-0.5 rounded-full', subjectChipClass[code as string] || 'bg-gray-100 text-gray-500']">
            {{ subjectLabel[code] || code }} {{ cnt }}
          </span>
        </div>
      </router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { realExamApi, SUBJECT_LABEL, type YearSummary } from '../api/real_exam'

const years = ref<YearSummary[]>([])
const loading = ref(false)
const subjectLabel = SUBJECT_LABEL

const subjectChipClass: Record<string, string> = {
  ds: 'bg-lime-100 text-lime-800',
  co: 'bg-blue-100 text-blue-800',
  os: 'bg-amber-100 text-amber-800',
  cn: 'bg-pink-100 text-pink-800',
}

const totalQuestions = computed(() =>
  years.value.reduce((acc, y) => acc + y.question_count, 0)
)

onMounted(async () => {
  loading.value = true
  try {
    const res = await realExamApi.listYears()
    years.value = res.data
  } finally {
    loading.value = false
  }
})
</script>
