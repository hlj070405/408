import client from './client'

export interface YearSummary {
  year: number
  question_count: number
  answered_count: number
  subjects: Record<string, number>
}

export interface QuestionLite {
  year: number
  number: string
  subject: string
  type: string
  stem_preview: string
  has_image: boolean
  needs_review: boolean
  has_answer: boolean
}

export interface QuestionListResponse {
  total: number
  items: QuestionLite[]
}

export interface QuestionFull {
  year: number
  number: string
  subject: string
  type: string
  stem: string
  options: Record<string, string>
  has_image: boolean
  image_desc: string | null
  page_idx: number | null
  score: number | null
  correct_answer: string | null
  reference_answer: string | null
  explanation_hint: string | null
  needs_review: boolean
  review_reasons: string[]
}

export interface RealExamFilter {
  year?: number
  subject?: string
  type?: string
  needs_review?: boolean
  page?: number
  page_size?: number
}

export const realExamApi = {
  listYears: () => client.get<YearSummary[]>('/real-exam/years'),
  listQuestions: (params: RealExamFilter) =>
    client.get<QuestionListResponse>('/real-exam/questions', { params }),
  getQuestion: (year: number, number: string) =>
    client.get<QuestionFull>(`/real-exam/questions/${year}/${number}`),
}

export const SUBJECT_LABEL: Record<string, string> = {
  ds: '数据结构',
  co: '计算机组成原理',
  os: '操作系统',
  cn: '计算机网络',
}
