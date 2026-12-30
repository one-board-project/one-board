import { apiAuthService } from './api'
import type { AuthService } from './types'

export type * from './types'

export const authService: AuthService = apiAuthService
