import { defineStore } from 'pinia'
import { ref } from 'vue'
import { quizApi, type QuestionBrief, type QuestionDetail, type QuestionFilter } from '../api/quiz'

export const useQuizStore = defineStore('quiz', () => {
  const questions = ref<QuestionBrief[]>([])
  const currentQuestion = ref<QuestionDetail | null>(null)
  const total = ref(0)
  const loading = ref(false)

  async function loadQuestions(filter: QuestionFilter) {
    loading.value = true
    try {
      const res = await quizApi.listQuestions(filter)
      questions.value = res.data.items
      total.value = res.data.total
    } finally {
      loading.value = false
    }
  }

  async function loadQuestion(id: number) {
    loading.value = true
    try {
      const res = await quizApi.getQuestion(id)
      currentQuestion.value = res.data
    } finally {
      loading.value = false
    }
  }

  async function submitAnswer(questionId: number, answer: string, timeSec?: number) {
    const res = await quizApi.submitAnswer({
      question_id: questionId,
      user_answer: answer,
      time_spent_sec: timeSec,
    })
    return res.data
  }

  return { questions, currentQuestion, total, loading, loadQuestions, loadQuestion, submitAnswer }
})
