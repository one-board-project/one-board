import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import type AppComponent from '../App.vue'
import type { GoogleId } from '../lib/googleIdentity'

const script = () => document.head.querySelector<HTMLScriptElement>('script[src*="gsi/client"]')

/** Stands in for Google's script once the page has asked for it. */
function finishLoading() {
  const google = {
    initialize: vi.fn<GoogleId['initialize']>(),
    renderButton: vi.fn<GoogleId['renderButton']>(),
  }
  window.google = { accounts: { id: google } }
  script()?.dispatchEvent(new Event('load'))
  const sendToken = (credential: string) =>
    google.initialize.mock.lastCall?.[0].callback({ credential })
  return { ...google, sendToken }
}

enableAutoUnmount(afterEach)

describe('Google sign-in', () => {
  let App: typeof AppComponent
  let router: (typeof import('../router'))['default']
  let authService: (typeof import('../services/auth'))['authService']

  async function visit(path: string) {
    const pinia = createPinia()
    setActivePinia(pinia)
    const wrapper = mount(App, { global: { plugins: [pinia, router] } })
    await router.push(path)
    await flushPromises()
    return wrapper
  }

  // The script loads once per page load, so each test starts with fresh modules.
  beforeEach(async () => {
    localStorage.clear()
    script()?.remove()
    delete window.google
    vi.stubEnv('VITE_GOOGLE_CLIENT_ID', 'client-id')
    vi.resetModules()
    App = (await import('../App.vue')).default
    router = (await import('../router')).default
    authService = (await import('../services/auth')).authService
  })
  afterEach(() => {
    vi.unstubAllEnvs()
    vi.restoreAllMocks()
  })

  it('signs in with the token and returns to the requested page', async () => {
    const signIn = vi.spyOn(authService, 'signInWithGoogle')
    await visit('/sign-in?redirect=/%3Ffrom%3Dlink')
    const google = finishLoading()
    await flushPromises()

    expect(google.initialize.mock.lastCall?.[0].client_id).toBe('client-id')
    expect(google.renderButton).toHaveBeenCalledTimes(1)

    google.sendToken('google-token')
    await flushPromises()
    expect(signIn).toHaveBeenCalledWith('google-token')
    expect(router.currentRoute.value.fullPath).toBe('/?from=link')
  })

  it('sets Google up once and shows the pseudonym after signing up', async () => {
    await visit('/sign-in')
    const google = finishLoading()
    await flushPromises()
    await router.push('/sign-up')
    await flushPromises()

    expect(google.initialize).toHaveBeenCalledTimes(1)
    expect(google.renderButton).toHaveBeenCalledTimes(2)
    google.sendToken('google-token')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('welcome')
  })

  it('shows why the backend refused the account', async () => {
    const { ApiError } = await import('../services/api')
    vi.spyOn(authService, 'signInWithGoogle').mockRejectedValue(
      new ApiError(401, 'This account is inactive.'),
    )
    const wrapper = await visit('/sign-in')
    const google = finishLoading()
    await flushPromises()
    google.sendToken('google-token')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toBe('This account is inactive.')
  })

  it('says when the script cannot load, and tries again on the next page', async () => {
    const wrapper = await visit('/sign-in')
    script()?.dispatchEvent(new Event('error'))
    await flushPromises()
    expect(wrapper.text()).toContain('Google sign-in could not load.')

    await router.push('/sign-up')
    await flushPromises()
    const google = finishLoading()
    await flushPromises()
    expect(google.renderButton).toHaveBeenCalledTimes(1)
  })

  it('does not contact Google without a client ID', async () => {
    vi.stubEnv('VITE_GOOGLE_CLIENT_ID', '')
    const wrapper = await visit('/sign-in')
    expect(wrapper.text()).toContain('Google sign-in is not set up yet.')
    expect(script()).toBeNull()
  })
})
