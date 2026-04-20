<template>
  <div class="max-w-4xl mx-auto px-4 sm:px-6 py-8">
    <div class="mb-6">
      <router-link :to="{ name: 'RealExamHome' }" class="text-sm text-gray-400 no-underline hover:text-indigo-600 hover:no-underline">&larr; 全部年份</router-link>
      <h1 class="text-2xl font-bold mt-2 mb-3">{{ year }} 年真题</h1>
      <div class="flex gap-2 flex-wrap">
        <button
          v-for="s in subjects"
          :key="s.code"
          :class="[
            'px-3.5 py-1.5 border rounded-full text-sm cursor-pointer transition-all',
            activeSubject === s.code
              ? 'bg-indigo-600 text-white border-indigo-600'
              : 'bg-white text-gray-600 border-gray-200 hover:border-indigo-400 hover:text-indigo-600'
          ]"
          @click="activeSubject = activeSubject === s.code ? '' : s.code"
        >{{ s.label }}</button>
      </div>
    </div>

    <div v-if="loading" class="text-center text-gray-400 py-12">加载中…</div>
    <div v-else-if="items.length === 0" class="text-center text-gray-400 py-12">无题目</div>

    <ol v-else class="list-none p-0 m-0 flex flex-col gap-2">
      <li
        v-for="q in items"
        :key="q.number"
        class="flex gap-3 py-3 px-4 border border-gray-200 rounded-lg bg-white cursor-pointer transition-all hover:border-indigo-400 hover:shadow-sm"
        @click="open(q)"
      >
        <div class="w-7 font-bold text-indigo-600 text-right shrink-0">{{ q.number }}</div>
        <div class="flex-1 min-w-0">
          <div class="text-sm text-gray-700 leading-relaxed mb-1.5">{{ q.stem_preview }}</div>
          <div class="flex gap-1.5 flex-wrap">
            <span :class="['text-[0.7rem] px-2 py-0.5 rounded-full', subjectChipClass[q.subject] || 'bg-gray-100 text-gray-500']">
              {{ SUBJECT_LABEL[q.subject] || q.subject }}
            </span>
            <span class="text-[0.7rem] px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">{{ q.type === 'single_choice' ? '单选' : '综合' }}</span>
            <span v-if="q.has_image" class="text-[0.7rem] px-2 py-0.5 rounded-full bg-gray-100 text-gray-500">图</span>
            <span v-if="q.needs_review" class="text-[0.7rem] px-2 py-0.5 rounded-full bg-red-100 text-red-800">待校对</span>
            <span v-if="q.has_answer" class="text-[0.7rem] px-2 py-0.5 rounded-full bg-green-100 text-green-800">已录答案</span>
          </div>
        </div>
      </li>
    </ol>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { realExamApi, SUBJECT_LABEL, type QuestionLite } from '../api/real_exam'

const router = useRouter()
const route = useRoute()
const year = computed(() => Number(route.params.year))

const items = ref<QuestionLite[]>([])
const loading = ref(false)
const activeSubject = ref<string>('')

const subjects = [
  { code: 'ds', label: '数据结构' },
  { code: 'co', label: '计算机组成原理' },
  { code: 'os', label: '操作系统' },
  { code: 'cn', label: '计算机网络' },
]

const subjectChipClass: Record<string, string> = {
  ds: 'bg-lime-100 text-lime-800',
  co: 'bg-blue-100 text-blue-800',
  os: 'bg-amber-100 text-amber-800',
  cn: 'bg-pink-100 text-pink-800',
}

async function load() {
  loading.value = true
  try {
    const res = await realExamApi.listQuestions({
      year: year.value,
      subject: activeSubject.value || undefined,
      page: 1,
      page_size: 200,
    })
    items.value = res.data.items
  } finally {
    loading.value = false
  }
}

function open(q: QuestionLite) {
  router.push({ name: 'RealExamPlay', params: { year: q.year, number: q.number } })
}

onMounted(load)
watch([year, activeSubject], load)
</script>
