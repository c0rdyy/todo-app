import { request } from './client'
import type { Credentials, User } from './types'

export const authApi = {
  register: (credentials: Credentials) => request<User>('POST', '/auth/register', credentials),
  login: (credentials: Credentials) => request<User>('POST', '/auth/login', credentials),
  logout: () => request<undefined>('POST', '/auth/logout'),
  me: () => request<User>('GET', '/auth/me'),
}
