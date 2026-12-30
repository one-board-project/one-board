import { vi } from 'vitest'

/** Screen tests run without a backend. Tests of the real services import them directly. */
vi.mock('@/services/auth', async () => {
  const { mockAuthService } = await import('@/services/auth/mock')
  return { authService: mockAuthService }
})
vi.mock('@/services/boards', async () => {
  const { mockBoardService } = await import('@/services/boards/mock')
  return { boardService: mockBoardService }
})
