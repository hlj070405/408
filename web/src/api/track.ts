import client from './client'

export interface SubjectStats {
  subject: string
  total_questions: number
  correct_count: number
  accuracy: number
  mastery_avg: number
  estimated_score: number
}

export interface TrendPoint {
  day: string
  total: number
  correct: number
  accuracy: number
}

export interface DashboardData {
  subjects: SubjectStats[]
  recent_wrong_count: number
  total_study_time_sec: number
  estimated_score: number | null
  total_questions: number
  total_correct: number
  trend: TrendPoint[]
}

export interface MasteryItem {
  knowledge_point_id: number
  knowledge_point_name: string
  subject: string | null
  total_attempts: number
  correct_count: number
  mastery_level: number
  last_practiced_at: string | null
}

export const trackApi = {
  getDashboard: () => client.get<DashboardData>('/track/dashboard'),
  getMastery: (subject?: string) =>
    client.get<MasteryItem[]>('/track/mastery', { params: { subject } }),
}
