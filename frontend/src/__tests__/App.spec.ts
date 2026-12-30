import { beforeEach, describe, expect, it, vi } from 'vitest'

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import App from '../App.vue'
import router from '../router'
import { authService } from '../services/auth'
import { useAuthStore } from '../stores/auth'

describe('App', () => {
  beforeEach(() => localStorage.clear())

  it('shows the homepage to a signed-in user', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    await useAuthStore().signInWithProvider('github')
    await router.push('/')
    const wrapper = mount(App, { global: { plugins: [pinia, router] } })
    await flushPromises()

    expect(wrapper.get('h1').text()).toMatch(/^Hi\s*Test$/)
  })
  it('shows the initials of the pseudonym in the header', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    vi.spyOn(authService, 'currentUser').mockResolvedValueOnce({
      fullName: 'Ada Obi',
      email: 'ada@example.test',
      pseudonym: 'SwiftOtter4821',
      emailVerified: false,
    })
    const wrapper = mount(App, { global: { plugins: [pinia, router] } })
    await useAuthStore().load()
    await router.push('/')
    await flushPromises()

    expect(wrapper.get('[aria-label="Account menu"]').text()).toBe('SO')
  })
})
