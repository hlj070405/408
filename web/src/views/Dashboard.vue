<template>
  <div class="max-w-4xl mx-auto px-4 sm:px-6 py-8">
    <div class="mb-8">
      <h1 class="text-2xl font-bold mb-1">学习仪表盘</h1>
      <p class="text-sm text-gray-400">数据驱动备考 · 精准定位薄弱点</p>
    </div>

    <div v-if="loading" class="flex flex-col items-center py-16 text-gray-400">
      <div class="w-8 h-8 border-3 border-gray-200 border-t-indigo-600 rounded-full animate-spin mb-3"></div>
      <p>加载中...</p>
    </div>

    <template v-else-if="data">
      <!-- 核心指标卡片 -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-8">
        <div v-for="stat in statsCards" :key="stat.label" :class="['rounded-xl p-5 flex items-center gap-3', stat.bg]">
          <div class="text-2xl">{{ stat.icon }}</div>
          <div>
            <div class="text-2xl font-bold">{{ stat.value }}</div>
            <div class="text-xs text-gray-500 mt-0.5">{{ stat.label }}</div>
          </div>
        </div>
      </div>

      <!-- 四科掌握度 -->
      <section class="mb-8">
        <h2 class="text-lg font-semibold mb-4 border-l-[3px] border-indigo-600 pl-3">各科掌握度</h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div v-for="s in subjectDisplay" :key="s.subject" class="border border-gray-200 rounded-xl p-4">
            <div class="flex items-center gap-2 mb-3">
              <span class="text-xl">{{ s.icon }}</span>
              <span class="font-semibold flex-1">{{ s.label }}</span>
              <span class="font-bold text-indigo-600 text-sm">{{ s.stats?.estimated_score ?? 0 }}分</span>
            </div>
            <div class="h-1.5 bg-gray-100 rounded-full overflow-hidden mb-2">
              <div class="h-full rounded-full transition-all duration-600" :style="{ width: `${(s.stats?.accuracy ?? 0) * 100}%`, background: s.color }"></div>
            </div>
            <div class="flex justify-between text-xs text-gray-400">
              <span>{{ s.stats?.total_questions ?? 0 }} 题</span>
              <span>正确率 {{ ((s.stats?.accuracy ?? 0) * 100).toFixed(1) }}%</span>
              <span>已做 {{ s.stats?.correct_count ?? 0 }} / {{ s.stats?.total_questions ?? 0 }}</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 近30天趋势 -->
      <section class="mb-8">
        <h2 class="text-lg font-semibold mb-4 border-l-[3px] border-indigo-600 pl-3">近30天做题趋势</h2>
        <div v-if="data.trend && data.trend.length > 0" class="flex items-end gap-1.5 h-[120px] border-b border-gray-200 pb-6 relative">
          <div
            v-for="point in data.trend.slice(-14)"
            :key="point.day"
            class="flex-1 flex flex-col items-center justify-end h-full gap-1"
            :title="`${point.day}: ${point.total}题`"
          >
            <div
              class="w-full bg-indigo-600 rounded-t opacity-70 hover:opacity-100 transition-opacity cursor-pointer min-h-[4px]"
              :style="{ height: `${Math.max((point.total / maxDaily) * 100, 4)}%` }"
            ></div>
            <span class="text-[0.65rem] text-gray-400">{{ point.day.slice(5) }}</span>
          </div>
        </div>
        <p v-else class="text-gray-400 text-sm text-center py-8">开始刷题后即可查看学习趋势</p>
      </section>

      <!-- 快速入口 -->
      <section class="mb-8">
        <h2 class="text-lg font-semibold mb-4 border-l-[3px] border-indigo-600 pl-3">继续学习</h2>
        <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
          <router-link v-for="a in actionCards" :key="a.to" :to="a.to"
                       class="border border-gray-200 rounded-xl p-4 flex items-center gap-3 no-underline text-inherit transition-all hover:border-indigo-400 hover:shadow-md hover:no-underline">
            <div class="text-2xl">{{ a.icon }}</div>
            <div>
              <div class="font-semibold text-sm">{{ a.title }}</div>
              <div class="text-xs text-gray-400 mt-0.5">{{ a.desc }}</div>
            </div>
          </router-link>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { trackApi } from '../api/track'
import type { DashboardData } from '../api/track'

const loading = ref(true)
const data = ref<DashboardData | null>(null)

const accuracyPercent = computed(() => {
  if (!data.value || data.value.total_questions === 0) return 0
  return ((data.value.total_correct / data.value.total_questions) * 100).toFixed(1)
})

const maxDaily = computed(() => {
  if (!data.value?.trend) return 1
  return Math.max(...data.value.trend.map(p => p.total), 1)
})

const statsCards = computed(() => [
  { icon: '📝', value: data.value!.total_questions, label: '累计做题', bg: 'bg-gradient-to-br from-indigo-50 to-indigo-100' },
  { icon: '✅', value: accuracyPercent.value + '%', label: '总体正确率', bg: 'bg-gradient-to-br from-green-50 to-green-100' },
  { icon: '📚', value: data.value!.recent_wrong_count, label: '本周错题', bg: 'bg-gradient-to-br from-amber-50 to-amber-100' },
  { icon: '🎯', value: data.value!.estimated_score ?? '—', label: '预估分数 / 150', bg: 'bg-gradient-to-br from-purple-50 to-purple-100' },
])

const SUBJECTS = [
  { subject: 'ds', label: '数据结构', icon: '🌲', color: '#4f46e5' },
  { subject: 'co', label: '计算机组成原理', icon: '🔧', color: '#7c3aed' },
  { subject: 'os', label: '操作系统', icon: '💻', color: '#0891b2' },
  { subject: 'cn', label: '计算机网络', icon: '🌐', color: '#059669' },
]

const subjectDisplay = computed(() =>
  SUBJECTS.map(s => ({
    ...s,
    stats: data.value?.subjects.find(sub => sub.subject === s.subject),
  }))
)

const actionCards = [
  { to: '/quiz', icon: '📋', title: '题库练习', desc: '按科目/知识点刷题' },
  { to: '/wrong-answers', icon: '📝', title: '错题本', desc: '攻克薄弱知识点' },
  { to: '/exam', icon: '⏱️', title: '套卷模拟', desc: '限时实战演练' },
  { to: '/ai-chat', icon: '🤖', title: 'AI 答疑', desc: 'RAG 精准召回' },
]

onMounted(async () => {
  try {
    const res = await trackApi.getDashboard()
    data.value = res.data
  } finally {
    loading.value = false
  }
})
</script>
