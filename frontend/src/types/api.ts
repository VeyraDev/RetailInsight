export interface ApiResponse<T = unknown> {
  code: number
  data: T
  msg: string
}

export const TOKEN_KEY = 'retailinsight_token'
export const USER_KEY = 'retailinsight_user'
