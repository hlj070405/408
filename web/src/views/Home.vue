<template>
  <div class="max-w-4xl mx-auto px-4 py-8">
    <!-- 未登录：展示 Landing Page -->
    <template v-if="!authStore.isLoggedIn()">
      <header class="text-center py-12 pb-8">
        <h1 class="text-5xl sm:text-6xl font-extrabold bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent mb-3">星星作废</h1>
        <p class="text-xl text-gray-500 mb-2">Star Void · 408 计算机考研智能辅助平台</p>
        <p class="text-gray-400 mb-8">17 年历年真题全收录 · AI 智能答疑 · 个人思维导图 · 完全开源</p>
        <div class="flex gap-3 justify-center">
          <router-link to="/register" class="px-6 py-2.5 rounded-lg bg-indigo-600 text-white font-semibold no-underline transition hover:bg-indigo-700 hover:no-underline shadow-md shadow-indigo-200">免费开始</router-link>
          <router-link to="/real-exam" class="px-6 py-2.5 rounded-lg bg-gray-100 text-gray-700 font-semibold no-underline transition hover:bg-gray-200 hover:no-underline">浏览真题</router-link>
        </div>
      </header>

      <section class="mb-12">
        <h2 class="text-center text-2xl font-bold mb-6">四大科目</h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div v-for="s in subjects" :key="s.code"
               class="border border-gray-200 rounded-xl p-5 text-center bg-white hover:border-indigo-300 hover:shadow-md transition group">
            <div class="text-3xl mb-2 group-hover:scale-110 transition-transform" v-html="s.icon"></div>
            <h3 class="font-semibold mb-1">{{ s.name }}</h3>
            <p class="text-sm text-gray-500 leading-relaxed">{{ s.desc }}</p>
          </div>
        </div>
      </section>

      <section class="mb-12">
        <h2 class="text-center text-2xl font-bold mb-6">核心特色</h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div v-for="f in features" :key="f.title"
               class="border border-gray-200 rounded-xl p-5 bg-white hover:border-indigo-300 hover:shadow-md transition">
            <h3 class="font-semibold mb-1.5" v-html="f.title"></h3>
            <p class="text-sm text-gray-500 leading-relaxed">{{ f.desc }}</p>
          </div>
        </div>
      </section>
    </template>

    <!-- 已登录：首页仪表盘 -->
    <template v-else>
      <header class="flex items-center justify-between mb-8 gap-4 flex-wrap">
        <div>
          <h1 class="text-2xl font-bold mb-1">👋 你好，{{ authStore.user?.nickname || authStore.user?.username }}！</h1>
          <p class="text-sm text-gray-400">{{ greetingText }}，继续保持！</p>
        </div>
        <div v-if="daysToExam > 0" class="text-center bg-gradient-to-br from-amber-50 to-amber-200 rounded-xl px-5 py-3 shrink-0">
          <div class="text-3xl font-extrabold text-amber-800 leading-none">{{ daysToExam }}</div>
          <div class="text-xs text-amber-600 mt-0.5">天后笔试</div>
        </div>
      </header>

      <!-- 今日任务卡片 -->
      <section class="mb-8">
        <h2 class="text-lg font-semibold mb-3 border-l-[3px] border-indigo-600 pl-3">⚡ 今日任务</h2>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div v-for="task in tasks" :key="task.route"
               class="border border-gray-200 rounded-xl p-4 flex items-center gap-3 cursor-pointer bg-white transition-all hover:border-indigo-400 hover:shadow-md hover:-translate-y-0.5"
               @click="$router.push(task.route)">
            <component :is="task.icon" :size="24" class="text-indigo-500 shrink-0" />
            <div class="flex-1 min-w-0">
              <div class="font-semibold text-[0.95rem]">{{ task.name }}</div>
              <div class="text-xs text-gray-400 truncate">{{ task.desc }}</div>
            </div>
            <ChevronRight :size="18" class="text-gray-300 shrink-0" />
          </div>
        </div>
      </section>

      <!-- 快速进度概览 -->
      <section v-if="dashData" class="mb-8">
        <div class="border border-gray-200 rounded-xl p-4 flex items-center bg-white gap-4 flex-wrap">
          <div v-for="stat in overviewStats" :key="stat.label" class="flex-1 text-center min-w-[80px]">
            <div class="text-2xl font-bold text-indigo-600">{{ stat.value }}</div>
            <div class="text-xs text-gray-400 mt-0.5">{{ stat.label }}</div>
          </div>
        </div>
        <router-link to="/dashboard" class="block text-center mt-3 text-indigo-600 text-sm no-underline hover:underline">查看完整仪表盘 →</router-link>
      </section>

      <!-- 快捷入口 -->
      <section>
        <h2 class="text-lg font-semibold mb-3 border-l-[3px] border-indigo-600 pl-3">继续学习</h2>
        <div class="flex flex-wrap gap-2">
          <router-link v-for="q in quickLinks" :key="q.to" :to="q.to"
                       class="flex items-center gap-2 px-4 py-2 border border-gray-200 rounded-full text-sm font-medium text-gray-600 bg-white no-underline transition-all hover:border-indigo-400 hover:text-indigo-600 hover:no-underline">
            <span v-html="q.icon"></span>
            <span>{{ q.label }}</span>
          </router-link>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useAuthStore } from '../stores/auth'
import { trackApi, type DashboardData } from '../api/track'
import { BookOpen, RotateCcw, Bot, FileText, ChevronRight } from 'lucide-vue-next'

const authStore = useAuthStore()
const dashData = ref<DashboardData | null>(null)

// 考试倒计时（每年12月最后一个周六）
const EXAM_DATE = new Date(new Date().getFullYear() + '-12-25')
const daysToExam = ref(Math.ceil((EXAM_DATE.getTime() - Date.now()) / (1000 * 60 * 60 * 24)))

const greetingText = computed(() => {
  const h = new Date().getHours()
  if (h < 12) return '上午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const accuracyPercent = computed(() => {
  if (!dashData.value || dashData.value.total_questions === 0) return 0
  return ((dashData.value.total_correct / dashData.value.total_questions) * 100).toFixed(1)
})

const recommendTask = computed(() => {
  if (!dashData.value) return '开始你的刷题之旅'
  if (dashData.value.total_questions === 0) return '从第一题开始'
  const subjects = dashData.value.subjects
  if (subjects.length === 0) return '各科均衡练习'
  const weakest = subjects.reduce((a, b) => (a.accuracy < b.accuracy ? a : b))
  const labels: Record<string, string> = { ds: '数据结构', co: '计算机组成原理', os: '操作系统', cn: '计算机网络' }
  return `薄弱科目：${labels[weakest.subject] || weakest.subject}`
})

function formatTime(sec: number): string {
  if (sec < 60) return `${sec}s`
  if (sec < 3600) return `${Math.floor(sec / 60)}m`
  return `${Math.floor(sec / 3600)}h${Math.floor((sec % 3600) / 60)}m`
}

const tasks = computed(() => [
  { route: '/quiz', name: '题库练习', desc: recommendTask.value, icon: BookOpen },
  { route: '/wrong-answers', name: '错题重做', desc: dashData.value && dashData.value.recent_wrong_count > 0 ? `本周 ${dashData.value.recent_wrong_count} 道错题待复习` : '暂无新增错题，继续保持！', icon: RotateCcw },
  { route: '/ai-chat', name: 'AI 答疑', desc: '有疑问随时问，AI 精准召回', icon: Bot },
  { route: '/exam', name: '套卷模拟', desc: '限时实战，检验学习效果', icon: FileText },
])

const overviewStats = computed(() => [
  { value: dashData.value!.total_questions, label: '累计做题' },
  { value: accuracyPercent.value + '%', label: '正确率' },
  { value: dashData.value!.estimated_score ?? '—', label: '预估 / 150' },
  { value: dashData.value!.total_study_time_sec ? formatTime(dashData.value!.total_study_time_sec) : '0', label: '学习时长' },
])

const subjects = [
  { code: 'ds', name: '数据结构', icon: '&#127793;', desc: '线性表、栈与队列、树、图、排序、查找' },
  { code: 'co', name: '计算机组成原理', icon: '&#128295;', desc: '数据表示、运算器、存储系统、指令系统、CPU、总线与I/O' },
  { code: 'os', name: '操作系统', icon: '&#128187;', desc: '进程管理、内存管理、文件管理、I/O管理' },
  { code: 'cn', name: '计算机网络', icon: '&#127760;', desc: '物理层、数据链路层、网络层、传输层、应用层' },
]

const features = [
  { title: '📖 真题为中心', desc: '2009-2025 共 17 年真题为锚，AI 以标准答案为基准讲解，不瞎编' },
  { title: '🤖 AI 智能答疑', desc: '基于题目上下文的精准答疑，不是泛泛而谈，而是针对你的具体问题' },
  { title: '📈 分数导向追踪', desc: '错题本 + 正确率分析 + 预估分数，精准定位薄弱环节' },
  { title: '💥 遗忘曲线提醒', desc: '根据艾宾浩斯记忆曲线自动提醒复习，告别遗忘' },
]

const quickLinks = [
  { to: '/real-exam', icon: '📋', label: '历年真题' },
  { to: '/knowledge-tree', icon: '📋', label: '知识点树' },
  { to: '/quiz?subject=ds', icon: '🌱', label: '数据结构' },
  { to: '/quiz?subject=co', icon: '🔧', label: '计组' },
  { to: '/quiz?subject=os', icon: '💻', label: '操作系统' },
  { to: '/quiz?subject=cn', icon: '🌐', label: '计算机网络' },
]

onMounted(async () => {
  if (authStore.isLoggedIn()) {
    try {
      const res = await trackApi.getDashboard()
      dashData.value = res.data
    } catch { /* 网络错误不影响首页展示 */ }
  }
})
</script>
