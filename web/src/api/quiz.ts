import client from './client'

export interface KnowledgePoint {
  id: number
  subject: string
  parent_id: number | null
  code: string
  name: string
  description: string | null
  sort_order: number
  children?: KnowledgePoint[]
}

export interface QuestionBrief {
  id: number
  subject: string
  question_type: string
  source: string
  year: number | null
  content: string
  difficulty: number
  score: number
  knowledge_point_id: number | null
}

export interface QuestionDetail extends QuestionBrief {
  options: Record<string, string> | null
  answer: string
  explanation: string | null
  created_at: string
}

export interface SubmitAnswerReq {
  question_id: number
  user_answer: string
  time_spent_sec?: number
}

export interface SubmitAnswerRes {
  is_correct: boolean
  correct_answer: string
  explanation: string | null
}

export interface PageResult<T> {
  items: T[]
  total: number
  page: number
  page_size: number
}

export interface QuestionFilter {
  subject?: string
  question_type?: string
  source?: string
  year?: number
  knowledge_point_id?: number
  page?: number
  page_size?: number
}

export const quizApi = {
  getKnowledgePoints: (subject?: string) =>
    client.get<KnowledgePoint[]>('/quiz/knowledge-points', { params: { subject } }),

  listQuestions: (params: QuestionFilter) =>
    client.get<PageResult<QuestionBrief>>('/quiz/questions', { params }),

  getQuestion: (id: number) =>
    client.get<QuestionDetail>(`/quiz/questions/${id}`),

  submitAnswer: (data: SubmitAnswerReq) =>
    client.post<SubmitAnswerRes>('/quiz/submit', data),
}
