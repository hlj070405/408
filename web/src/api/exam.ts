import client from './client'

export interface ExamQuestionItem {
  question_id: number
  order: number
  score: number
}

export interface StartExamRes {
  exam_id: number
  title: string
  questions: ExamQuestionItem[]
  total_questions: number
  time_limit_minutes: number
}

export interface ExamHistory {
  id: number
  title: string
  year: number | null
  subject: string | null
  time_limit_minutes: number
  is_completed: boolean
  started_at: string
  submitted_at: string | null
  total_score: number
  created_at: string
}

export interface SubmitExamRes {
  exam_id: number
  total_score: number
  max_score: number
  details: Array<{
    question_id: number
    order: number
    is_correct: boolean
    score: number
    max_score: number
  }>
}

export const examApi = {
  startExam: (data: { year?: number; subject?: string; time_limit_minutes?: number }) =>
    client.post<StartExamRes>('/exam/start', data),
  submitExam: (examId: number, answers: Record<number, string>, submittedAt?: string) =>
    client.post<SubmitExamRes>(`/exam/${examId}/submit`, { answers, submitted_at: submittedAt }),
  getHistory: (limit = 10) =>
    client.get<ExamHistory[]>('/exam/history', { params: { limit } }),
}
