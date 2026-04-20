import client from './client'

export interface RegisterReq {
  username: string
  email: string
  password: string
  nickname?: string
}

export interface LoginReq {
  username: string
  password: string
}

export interface TokenRes {
  access_token: string
  token_type: string
}

export interface UserRes {
  id: number
  username: string
  email: string
  nickname: string | null
  avatar_url: string | null
  is_active: boolean
  created_at: string
}

export const authApi = {
  register: (data: RegisterReq) => client.post<UserRes>('/auth/register', data),
  login: (data: LoginReq) => client.post<TokenRes>('/auth/login', data),
  getMe: () => client.get<UserRes>('/auth/me'),
}
