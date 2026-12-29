import { beforeEach, describe, expect, it } from 'vitest'

import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import App from '../App.vue'
import router from '../router'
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
})
