import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import App from '../App.vue'
import router from '../router'
import { ApiError } from '../services/api'
import { boardService } from '../services/boards'
import { resetMockBoards } from '../services/boards/mock'
import { useAuthStore } from '../stores/auth'

async function visit(path: string, { signedIn = true } = {}) {
  const pinia = createPinia()
  setActivePinia(pinia)
  if (signedIn) await useAuthStore().signInWithProvider('github')
  const wrapper = mount(App, { global: { plugins: [pinia, router] } })
  await router.push(path)
  await flushPromises()
  return wrapper
}

enableAutoUnmount(afterEach)

describe('shared board link', () => {
  beforeEach(async () => {
    localStorage.clear()
    resetMockBoards()
  })
  afterEach(() => vi.restoreAllMocks())

  it('joins the board and shows it on the homepage', async () => {
    const wrapper = await visit('/j/p4n8wd')
    expect(router.currentRoute.value.name).toBe('home')
    expect(wrapper.text()).toContain('Your active board')
    expect(wrapper.text()).toContain('Data link layer')
  })

  it('asks a signed-out visitor to sign in, then joins', async () => {
    const joinBoard = vi.spyOn(boardService, 'joinBoard')
    const wrapper = await visit('/j/p4n8wd', { signedIn: false })
    expect(router.currentRoute.value.name).toBe('sign-in')
    expect(joinBoard).not.toHaveBeenCalled()

    await wrapper.get('a[href^="/sign-up"]').trigger('click', { button: 0 })
    await flushPromises()
    await wrapper.get('input[autocomplete="name"]').setValue('Ada Obi')
    await wrapper.get('input[type="email"]').setValue('ada@example.test')
    await wrapper.get('input[type="password"]').setValue('not-a-real-password')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    await wrapper.get('main a').trigger('click', { button: 0 })
    await flushPromises()

    expect(joinBoard).toHaveBeenCalledExactlyOnceWith('p4n8wd')
    expect(wrapper.text()).toContain('Your active board')
  })

  it.each([
    [404, 'We couldn’t find this board'],
    [410, 'This session has ended'],
    [409, 'You’re already on another board'],
  ])('explains a %i and leads back to the homepage', async (status, title) => {
    vi.spyOn(boardService, 'joinBoard').mockRejectedValue(new ApiError(status, 'No.'))
    const wrapper = await visit('/j/p4n8wd')

    expect(wrapper.get('[role="alert"]').text()).toContain(title)
    expect(wrapper.get('[role="alert"] a').attributes('href')).toBe('/')
    expect(wrapper.find('[role="alert"] button').exists()).toBe(false)
  })

  it('offers another try after a connection problem', async () => {
    vi.spyOn(boardService, 'joinBoard').mockRejectedValueOnce(new ApiError(0, 'Offline.'))
    const wrapper = await visit('/j/p4n8wd')
    expect(wrapper.text()).toContain('We couldn’t join this board')

    await wrapper.get('[role="alert"] button').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('home')
    expect(wrapper.text()).toContain('Your active board')
  })
})
