import client from './client'

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
}

export interface AgentChatReq {
  messages: ChatMessage[]
  question_id?: number
  knowledge_point_id?: number
}

export interface AgentChatRes {
  reply: string
  tool_calls: Array<{ tool_name: string; tool_args: Record<string, unknown>; result?: string }>
  rag_results: Array<{
    chunk_id: number
    content: string
    score: number
    source_url: string | null
    timestamp_start: number | null
    timestamp_end: number | null
    image_url: string | null
    document_title: string
  }>
}

export const agentApi = {
  chat: (data: AgentChatReq) => client.post<AgentChatRes>('/agent/chat', data),
}
