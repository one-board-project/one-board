import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import App from '../App.vue'
import router from '../router'
import { safeRedirect } from '../router/redirect'
import { ApiError } from '../services/api'
import { authService } from '../services/auth'
import { useAuthStore } from '../stores/auth'

async function visit(path: string) {
  const pinia = createPinia()
  setActivePinia(pinia)
  // Mount first: the route guard reads the store from the app the router is installed in.
  const wrapper = mount(App, { global: { plugins: [pinia, router] } })
  await router.push(path)
  await flushPromises()
  return wrapper
}

enableAutoUnmount(afterEach)

describe('sign in and signup', () => {
  beforeEach(() => localStorage.clear())

  it('sends a signed-out visitor to sign in and remembers where they were going', async () => {
    await visit('/?from=link')
    expect(router.currentRoute.value.name).toBe('sign-in')
    expect(router.currentRoute.value.query.redirect).toBe('/?from=link')
  })

  it('creates an account, shows the pseudonym, then returns to the requested page', async () => {
    const wrapper = await visit('/sign-up?redirect=/%3Ffrom%3Dlink')
    await wrapper.find('input[autocomplete="name"]').setValue('Ada Obi')
    await wrapper.find('input[type="email"]').setValue('Ada@Example.test')
    await wrapper.find('input[type="password"]').setValue('not-a-real-password')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('welcome')
    const user = useAuthStore().user
    expect(user?.email).toBe('ada@example.test')
    expect(wrapper.get('[data-testid="pseudonym"]').text()).toBe(`@${user?.pseudonym}`)
    expect(wrapper.get('main').text()).not.toContain('Ada')

    await wrapper.get('main a').trigger('click', { button: 0 })
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/?from=link')
  })

  it('shows backend errors under the signup fields until they are edited', async () => {
    const signUp = vi.spyOn(authService, 'signUp').mockRejectedValue(
      new ApiError(400, 'Email problem.', {
        email: 'Email problem.',
        password: 'Password problem.',
      }),
    )
    const wrapper = await visit('/sign-up')
    const email = wrapper.get('input[type="email"]')
    const password = wrapper.get('input[type="password"]')
    const focus = vi.spyOn(email.element as HTMLInputElement, 'focus')
    const messageFor = (input: typeof email) =>
      wrapper.get(`[id="${input.attributes('aria-describedby')}"]`).text()

    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('sign-up')
    expect(messageFor(email)).toBe('Email problem.')
    expect(messageFor(password)).toBe('Password problem.')
    expect(wrapper.find('[role="alert"]').exists()).toBe(false)
    expect(focus).toHaveBeenCalledTimes(1)

    await email.setValue('other@example.test')
    expect(wrapper.text()).not.toContain('Email problem.')

    // The same problem again must show again.
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(messageFor(email)).toBe('Email problem.')
    signUp.mockRestore()
  })

  it('shows a signup error that belongs to no field above the button', async () => {
    const signUp = vi
      .spyOn(authService, 'signUp')
      .mockRejectedValue(new ApiError(400, 'Odd problem.', { something_else: 'Odd problem.' }))
    const wrapper = await visit('/sign-up')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toBe('Odd problem.')
    signUp.mockRestore()
  })

  it('shows why sign in failed', async () => {
    const wrapper = await visit('/sign-in')
    await wrapper.find('input[type="email"]').setValue('nobody@example.test')
    await wrapper.find('input[type="password"]').setValue('not-a-real-password')
    await wrapper.find('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toBe('Email or password is incorrect.')
  })

  it('shows field problems under the fields, without the browser popup', async () => {
    const wrapper = await visit('/sign-in')
    const form = wrapper.get('form').element as HTMLFormElement
    const email = wrapper.get('input[type="email"]')
    let popupSuppressed = false
    email.element.addEventListener('invalid', (event) => {
      popupSuppressed = event.defaultPrevented
    })

    // What the browser does on submit: it raises `invalid` on each bad field.
    form.checkValidity()
    await flushPromises()

    expect(popupSuppressed).toBe(true)
    expect(wrapper.text()).toContain('Email is required.')
    expect(wrapper.text()).toContain('Password is required.')
    expect(email.attributes('aria-invalid')).toBe('true')

    await email.setValue('someone@example.test')
    expect(wrapper.text()).not.toContain('Email is required.')
  })

  it('disables the submit button while sending', async () => {
    let finish = () => {}
    const signIn = vi.spyOn(authService, 'signIn').mockReturnValue(
      new Promise((_, reject) => {
        finish = () => reject(new Error('stop'))
      }),
    )
    const wrapper = await visit('/sign-in')
    const button = wrapper.get('button[type="submit"]')

    await wrapper.get('form').trigger('submit')
    expect(button.attributes('disabled')).toBeDefined()
    await wrapper.get('form').trigger('submit')
    expect(signIn).toHaveBeenCalledTimes(1)

    finish()
    await flushPromises()
    expect(button.attributes('disabled')).toBeUndefined()
    signIn.mockRestore()
  })

  it('keeps backlog features hidden', async () => {
    const wrapper = await visit('/sign-in')
    expect(wrapper.text()).not.toContain('Forgot password?')
    expect(router.resolve('/forgot-password').matched).toHaveLength(0)
    expect(router.resolve('/interests').matched).toHaveLength(0)
  })

  it('never redirects to another site', () => {
    expect(safeRedirect('/b/abc')).toBe('/b/abc')
    for (const unsafe of ['https://evil.test', '//evil.test', '/\\evil.test', undefined]) {
      expect(safeRedirect(unsafe)).toBe('/')
    }
  })
})
