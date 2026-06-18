import request from './request'
import type { ApiResponse } from '@/types/api'

export interface LoginPayload {
  username: string
  password: string
}

export interface RegisterPayload extends LoginPayload {
  email: string
}

export interface AuthResult {
  access_token: string
  token_type: string
  user_id: number
  username: string
}

export interface UserProfile {
  id: number
  username: string
  email: string
}

export function login(data: LoginPayload) {
  return request.post<ApiResponse<AuthResult>>('/auth/login', data)
}

export function register(data: RegisterPayload) {
  return request.post<ApiResponse<AuthResult>>('/auth/register', data)
}

export function getProfile() {
  return request.get<ApiResponse<UserProfile>>('/auth/profile')
}
