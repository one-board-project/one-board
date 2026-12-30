import { vi } from 'vitest'

/** Screen tests run without a backend. Tests of the real service import it directly. */
vi.mock('@/services/auth', async () => {
  const { mockAuthService } = await import('@/services/auth/mock')
  return { authService: mockAuthService }
})
