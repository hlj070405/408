import client from './client'

export interface RAGChunk {
  chunk_id: number
  content: string
  score: number
  source_url: string | null
  timestamp_start: number | null
  timestamp_end: number | null
  image_url: string | null
  document_title: string
  source_type: string
  knowledge_point_code: string | null
  knowledge_point_name: string | null
}

export interface RAGSearchRes {
  results: RAGChunk[]
  query: string
  total_found: number
}

export interface DocumentImportReq {
  title: string
  subject?: string
  source_type: string
  source_url?: string
  knowledge_point_id?: number
  chunks: Array<{
    content: string
    knowledge_point_id?: number
    timestamp_start?: number
    timestamp_end?: number
    image_url?: string
    chunk_index: number
  }>
}

export const ragApi = {
  search: (query: string, subject?: string, knowledge_point_id?: number) =>
    client.post<RAGSearchRes>('/rag/search', {
      query,
      subject,
      knowledge_point_id,
      top_k: 5,
    }),
  importDocument: (data: DocumentImportReq) =>
    client.post('/rag/documents', data),
  listDocuments: (knowledge_point_id?: number) =>
    client.get('/rag/documents', { params: { knowledge_point_id } }),
  chunkPreview: (text: string, chunk_size = 500) =>
    client.get<Array<{ index: number; content: string; length: number }>>('/rag/chunk-preview', {
      params: { text, chunk_size },
    }),
}
