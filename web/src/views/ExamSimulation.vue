<template>
  <div class="max-w-4xl mx-auto px-4 sm:px-6 py-8">
    <!-- 选卷界面 -->
    <div v-if="!examStarted">
      <div class="mb-6">
        <h1 class="text-2xl font-bold mb-1">套卷模拟</h1>
        <p class="text-sm text-gray-400">限时实战演练 · 还原真实考场节奏</p>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
        <div class="border border-gray-200 rounded-xl p-5 bg-white cursor-pointer transition-all hover:-translate-y-0.5 hover:border-indigo-400 hover:shadow-md" @click="startExam()">
          <div class="text-3xl mb-3">📋</div>
          <div class="font-bold mb-1">全科模拟卷</div>
          <div class="text-sm text-gray-500 leading-relaxed min-h-[2.8em]">数据结构 + 计组 + 操作系统 + 计算机网络</div>
          <div class="mt-3 text-indigo-600 font-semibold text-sm">47题 · 180分钟</div>
        </div>

        <div v-for="year in [2024, 2023, 2022, 2021, 2020]" :key="year"
             class="border border-gray-200 rounded-xl p-5 bg-white transition-all hover:-translate-y-0.5 hover:border-indigo-400 hover:shadow-md">
          <div class="text-3xl mb-3">📜</div>
          <div class="font-bold mb-1">{{ year }} 年真题</div>
          <div class="text-sm text-gray-500 leading-relaxed min-h-[2.8em]">历年统考真题</div>
          <div class="mt-3 text-indigo-600 font-semibold text-sm">{{ year }} 年 · 47题 · 180分钟</div>
          <button class="mt-3 w-full py-2 rounded-lg bg-indigo-600 text-white font-semibold text-sm cursor-pointer transition hover:bg-indigo-700" @click="startExam(year)">开始作答</button>
        </div>
      </div>

      <div v-if="history.length > 0">
        <h2 class="text-lg font-semibold mb-3">考试记录</h2>
        <div class="flex flex-col gap-3">
          <div v-for="item in history" :key="item.id" class="border border-gray-200 rounded-xl p-4 bg-white">
            <div class="font-semibold mb-1">{{ item.title }}</div>
            <div class="flex gap-3 text-sm text-gray-400">
              <span>{{ formatDate(item.created_at) }}</span>
              <span v-if="item.is_completed" class="text-green-600 font-bold">{{ item.total_score }} 分</span>
              <span v-else class="text-amber-500 font-bold">进行中</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 答题界面 -->
    <div v-else-if="!showResult">
      <div class="flex gap-3 items-center justify-between flex-wrap mb-4">
        <div class="text-lg font-bold">{{ examMeta?.title }}</div>
        <div :class="['min-w-[110px] text-center rounded-full px-4 py-1.5 font-bold text-sm', remainingMinutes < 20 ? 'bg-red-100 text-red-700' : 'bg-indigo-50 text-indigo-800']">
          ⏱ {{ formatTime(remainingSeconds) }}
        </div>
        <button class="px-4 py-2 rounded-lg bg-gray-900 text-white font-semibold text-sm cursor-pointer transition hover:bg-gray-800" @click="showSubmitModal = true">交卷</button>
      </div>

      <div class="w-full h-2 rounded-full bg-gray-200 overflow-hidden">
        <div class="h-full bg-gradient-to-r from-indigo-600 to-purple-600" :style="{ width: `${((currentIndex + 1) / totalQuestions) * 100}%` }"></div>
      </div>
      <div class="text-sm text-gray-500 mt-2 mb-4">第 {{ currentIndex + 1 }} / {{ totalQuestions }} 题</div>

      <div v-if="currentQuestion" class="border border-gray-200 rounded-xl bg-white p-5">
        <div class="flex gap-2 items-center flex-wrap mb-4">
          <span class="text-xs px-2.5 py-0.5 rounded-full bg-indigo-100 text-indigo-800">{{ subjectLabel(currentQuestion.subject) }}</span>
          <span class="text-xs px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800">{{ typeLabel(currentQuestion.question_type) }}</span>
          <span class="text-indigo-600 font-bold text-sm">{{ currentQuestion.score }}分</span>
        </div>

        <div class="leading-7 text-base mb-5" v-html="currentQuestion.content"></div>

        <div v-if="isChoiceQuestion(currentQuestion)" class="flex flex-col gap-2 mt-4">
          <div
            v-for="(text, key) in currentQuestion.options"
            :key="key"
            :class="[
              'flex gap-3 items-start border rounded-lg px-4 py-3 cursor-pointer transition-all',
              answers[currentQuestion.id] === String(key) ? 'border-indigo-500 bg-indigo-50' : 'border-gray-200 hover:border-indigo-400 hover:-translate-y-px'
            ]"
            @click="answers[currentQuestion.id] = String(key)"
          >
            <span class="font-bold text-indigo-600 min-w-[1.25rem]">{{ key }}</span>
            <span>{{ text }}</span>
          </div>
        </div>

        <div v-else class="mt-5">
          <textarea
            v-model="answers[currentQuestion.id]"
            rows="4"
            placeholder="请输入你的答案..."
            class="w-full border border-gray-300 rounded-lg px-4 py-3 resize-y min-h-[120px] text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
          />
        </div>
      </div>

      <div class="flex items-center justify-between gap-3 mt-4 flex-wrap">
        <button :disabled="currentIndex === 0" @click="currentIndex -= 1"
                class="px-4 py-2 border border-gray-300 rounded-lg bg-white font-semibold text-sm cursor-pointer transition disabled:opacity-40 disabled:cursor-not-allowed hover:border-indigo-400">上一题</button>

        <div class="flex flex-wrap gap-1 justify-center flex-1">
          <span
            v-for="(question, index) in questions"
            :key="question.id"
            :class="[
              'w-2.5 h-2.5 rounded-full cursor-pointer transition-all',
              index === currentIndex ? 'bg-indigo-600 scale-115' :
              answers[question.id] ? 'bg-green-500' : 'bg-gray-300'
            ]"
            @click="currentIndex = index"
          ></span>
        </div>

        <button v-if="currentIndex < totalQuestions - 1" @click="currentIndex += 1"
                class="px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold text-sm cursor-pointer transition hover:bg-indigo-700">下一题</button>
        <button v-else @click="showSubmitModal = true"
                class="px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold text-sm cursor-pointer transition hover:bg-indigo-700">交卷</button>
      </div>
    </div>

    <!-- 交卷确认 Modal -->
    <div v-if="showSubmitModal" class="fixed inset-0 bg-gray-900/45 flex items-center justify-center p-4 z-20" @click.self="showSubmitModal = false">
      <div class="w-full max-w-[420px] bg-white rounded-2xl p-5">
        <h3 class="text-lg font-bold mb-3">确认交卷？</h3>
        <p>已作答 <strong>{{ answeredCount }}</strong> / {{ totalQuestions }} 题</p>
        <p v-if="answeredCount < totalQuestions" class="text-amber-700 font-semibold">还有 {{ totalQuestions - answeredCount }} 题未作答</p>
        <div class="flex justify-end gap-3 mt-4">
          <button class="px-4 py-2 rounded-lg bg-gray-100 text-gray-800 font-semibold text-sm cursor-pointer transition hover:bg-gray-200" @click="showSubmitModal = false">继续答题</button>
          <button class="px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold text-sm cursor-pointer transition hover:bg-indigo-700" @click="submitExam">确认交卷</button>
        </div>
      </div>
    </div>

    <!-- 成绩页 -->
    <div v-if="showResult && result" class="flex justify-center pt-8">
      <div class="w-full max-w-[560px] border border-gray-200 rounded-2xl bg-white p-8 text-center">
        <h2 class="text-xl font-bold mb-5">成绩公布</h2>
        <div class="mx-auto w-[180px] h-[180px] rounded-full border-[10px] border-indigo-100 flex flex-col items-center justify-center">
          <div class="text-4xl font-extrabold text-indigo-800">{{ result.total_score }}</div>
          <div class="text-sm text-gray-500 mt-1">满分 {{ result.max_score }}</div>
        </div>
        <div class="w-full h-2.5 rounded-full bg-gray-200 overflow-hidden mt-5">
          <div class="h-full bg-gradient-to-r from-indigo-600 to-green-500" :style="{ width: `${result.max_score ? (result.total_score / result.max_score) * 100 : 0}%` }"></div>
        </div>
        <div class="flex justify-center gap-3 mt-6 flex-wrap">
          <router-link to="/quiz" class="px-5 py-2.5 rounded-lg bg-indigo-600 text-white font-semibold no-underline transition hover:bg-indigo-700 hover:no-underline">继续刷题</router-link>
          <router-link to="/dashboard" class="px-5 py-2.5 rounded-lg bg-gray-100 text-gray-800 font-semibold no-underline transition hover:bg-gray-200 hover:no-underline">查看仪表盘</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { examApi, type ExamHistory, type StartExamRes, type SubmitExamRes } from '../api/exam'
import { quizApi, type QuestionDetail } from '../api/quiz'

interface ExamQuestion extends QuestionDetail {
  order: number
}

const history = ref<ExamHistory[]>([])
const examStarted = ref(false)
const showResult = ref(false)
const examMeta = ref<StartExamRes | null>(null)
const questions = ref<ExamQuestion[]>([])
const answers = ref<Record<number, string>>({})
const currentIndex = ref(0)
const showSubmitModal = ref(false)
const result = ref<SubmitExamRes | null>(null)
const remainingSeconds = ref(0)

let timer: ReturnType<typeof setInterval> | null = null

const totalQuestions = computed(() => questions.value.length)
const answeredCount = computed(() => questions.value.filter(q => answers.value[q.id]?.trim()).length)
const remainingMinutes = computed(() => Math.floor(remainingSeconds.value / 60))
const currentQuestion = computed(() => questions.value[currentIndex.value] ?? null)

function subjectLabel(subject: string) {
  return ({ ds: '数据结构', co: '计组', os: '操作系统', cn: '计网' }[subject] || subject)
}

function typeLabel(type: string) {
  return ({
    single_choice: '单选',
    multi_choice: '多选',
    fill_blank: '填空',
    short_answer: '简答',
    algorithm: '算法',
  }[type] || type)
}

function isChoiceQuestion(question: QuestionDetail) {
  return !!question.options && (question.question_type === 'single_choice' || question.question_type === 'multi_choice')
}

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60)
  const secs = seconds % 60
  return `${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

function formatDate(value: string) {
  return new Date(value).toLocaleDateString('zh-CN')
}

function clearTimer() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

async function loadHistory() {
  const res = await examApi.getHistory(5)
  history.value = res.data
}

async function startExam(year?: number) {
  const res = await examApi.startExam({ year, time_limit_minutes: 180 })
  examMeta.value = res.data
  answers.value = {}
  currentIndex.value = 0
  remainingSeconds.value = res.data.time_limit_minutes * 60
  examStarted.value = true
  showResult.value = false
  showSubmitModal.value = false
  result.value = null

  const detailList = await Promise.all(
    res.data.questions.map(async (question, index) => {
      const detailRes = await quizApi.getQuestion(question.question_id)
      return {
        ...detailRes.data,
        order: index + 1,
        score: question.score,
      }
    })
  )

  questions.value = detailList

  clearTimer()
  timer = setInterval(() => {
    if (remainingSeconds.value > 0) {
      remainingSeconds.value -= 1
      return
    }
    clearTimer()
    submitExam()
  }, 1000)
}

async function submitExam() {
  showSubmitModal.value = false
  clearTimer()

  if (!examMeta.value) return

  const payload: Record<number, string> = {}
  for (const question of questions.value) {
    payload[question.id] = answers.value[question.id] || ''
  }

  const res = await examApi.submitExam(examMeta.value.exam_id, payload)
  result.value = res.data
  showResult.value = true
}

onMounted(async () => {
  await loadHistory()
})

onUnmounted(() => {
  clearTimer()
})
</script>