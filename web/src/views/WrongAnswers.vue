<template>
  <div class="max-w-3xl mx-auto px-4 sm:px-6 py-8">
    <div class="mb-6">
      <h1 class="text-2xl font-bold mb-1">错题本</h1>
      <p class="text-sm text-gray-400">智能聚类 · 周期性重做 · 查漏补缺</p>
    </div>

    <div v-if="loading" class="text-center text-gray-400 py-12">加载中...</div>

    <template v-else>
      <div class="flex items-center justify-between mb-6">
        <span class="font-semibold text-red-500">共 {{ total }} 道错题</span>
        <router-link to="/quiz?filter=wrong" class="px-4 py-1.5 rounded-lg border border-indigo-500 text-indigo-600 text-sm font-semibold no-underline hover:bg-indigo-50 hover:no-underline transition">继续攻克</router-link>
      </div>

      <div v-if="items.length === 0" class="text-center py-16">
        <div class="text-5xl mb-4">🎉</div>
        <h3 class="text-xl font-semibold mb-2">暂无错题</h3>
        <p class="text-gray-400 mb-6">太棒了！你已经掌握了所有做过的题目</p>
        <router-link to="/quiz" class="px-6 py-2.5 rounded-lg bg-indigo-600 text-white font-semibold no-underline hover:bg-indigo-700 hover:no-underline transition">去刷题</router-link>
      </div>

      <div v-else class="flex flex-col gap-3">
        <div
          v-for="item in items"
          :key="item.answer_id"
          class="border border-red-200 border-l-4 border-l-red-500 rounded-lg p-4 cursor-pointer bg-white transition-all hover:shadow-md hover:-translate-y-0.5"
          @click="$router.push(`/quiz/${item.question_id}`)"
        >
          <div class="flex gap-2 items-center mb-2 flex-wrap">
            <span class="text-[0.7rem] px-2 py-0.5 rounded bg-red-50 text-red-800">{{ subjectLabel(item.subject) }}</span>
            <span class="text-[0.7rem] px-2 py-0.5 rounded bg-orange-50 text-orange-800">{{ typeLabel(item.question_type) }}</span>
            <span class="ml-auto text-xs text-gray-400">{{ formatDate(item.created_at) }}</span>
          </div>
          <p class="text-sm text-gray-700 leading-relaxed mb-2 m-0">{{ item.content.slice(0, 120) }}{{ item.content.length > 120 ? '...' : '' }}</p>
          <div class="flex gap-4 flex-wrap">
            <span class="text-xs text-red-500">你的答案：{{ item.user_answer }}</span>
            <span class="text-xs text-green-600 font-semibold">正确答案：{{ item.correct_answer }}</span>
          </div>
        </div>
      </div>

      <div v-if="total > pageSize" class="flex justify-center gap-4 mt-6 items-center">
        <button :disabled="page <= 1" @click="page--; load()"
                class="px-4 py-1.5 border border-gray-200 rounded-md bg-white text-sm cursor-pointer disabled:opacity-40 disabled:cursor-default transition hover:border-indigo-400">上一页</button>
        <span class="text-sm text-gray-500">第 {{ page }} 页</span>
        <button :disabled="page * pageSize >= total" @click="page++; load()"
                class="px-4 py-1.5 border border-gray-200 rounded-md bg-white text-sm cursor-pointer disabled:opacity-40 disabled:cursor-default transition hover:border-indigo-400">下一页</button>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import client from '../api/client'

const loading = ref(false)
const items = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 20

async function load() {
  loading.value = true
  try {
    const res = await client.get('/quiz/wrong-answers', {
      params: { page: page.value, page_size: pageSize },
    })
    items.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

const subjectLabel = (s: string) => ({ ds: '数据结构', co: '计组', os: '操作系统', cn: '计网' }[s] || s)
const typeLabel = (t: string) => ({
  single_choice: '单选', multi_choice: '多选', fill_blank: '填空',
  short_answer: '简答', algorithm: '算法',
}[t] || t)
const formatDate = (d: string) => new Date(d).toLocaleDateString('zh-CN')

onMounted(load)
</script>
