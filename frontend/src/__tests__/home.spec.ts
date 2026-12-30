import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import App from '../App.vue'
import { tokenFromLink } from '../lib/boardLink'
import router from '../router'
import { boardService } from '../services/boards'
import { resetMockBoards } from '../services/boards/mock'
import { useAuthStore } from '../stores/auth'

/** Dialogs are drawn at the end of the page, outside the app, so tests read the whole page. */
const page = () => document.body.textContent ?? ''

function button(label: string) {
  const found = [...document.querySelectorAll('button')].find(
    (item) => (item.getAttribute('aria-label') ?? item.textContent?.trim()) === label,
  )
  return found ?? null
}

async function click(label: string) {
  button(label)?.click()
  await flushPromises()
}

async function visitHome() {
  const pinia = createPinia()
  setActivePinia(pinia)
  await useAuthStore().signUp({
    fullName: 'Ada Obi',
    email: 'ada@example.test',
    password: 'unused',
  })
  await router.push('/')
  const wrapper = mount(App, { global: { plugins: [pinia, router] }, attachTo: document.body })
  await flushPromises()
  return wrapper
}

enableAutoUnmount(afterEach)

describe('homepage', () => {
  beforeEach(() => {
    localStorage.clear()
    resetMockBoards()
  })
  afterEach(() => vi.restoreAllMocks())

  it('greets by first name and offers join and create when there is no active board', async () => {
    const wrapper = await visitHome()
    expect(wrapper.get('h1').text()).toMatch(/^Hi\s*Ada$/)
    expect(page()).not.toContain('Obi')
    expect(page()).toContain('Join a study board')
    expect(button('Create a study board')).not.toBeNull()
    expect(page()).toContain('Ended 19 Dec')
    expect(page()).toContain('Left 17 Dec')
  })

  it('creates a board, shows its link, then offers only the active board', async () => {
    const wrapper = await visitHome()
    await click('Create a study board')

    const [courseCode, topic] = document.querySelectorAll<HTMLInputElement>('[role="dialog"] input')
    for (const [input, value] of [
      [courseCode, 'csc401'],
      [topic, 'Compilers'],
    ] as const) {
      input!.value = value
      input!.dispatchEvent(new Event('input'))
    }
    await flushPromises()
    await click('Create board')

    expect(page()).toContain('Your board is ready')
    expect(document.querySelector<HTMLInputElement>('[role="dialog"] input')?.value).toMatch(
      /\/j\/[a-z0-9]{6}$/,
    )

    await click('Done')
    expect(document.querySelector('[role="dialog"]')).toBeNull()
    expect(wrapper.text()).toContain('Your active board')
    expect(wrapper.text()).toContain('CSC401')
    expect(wrapper.text()).toContain('Active now · 1 peer')
    // The board page does not exist yet (#8).
    expect(button('Open board')).toBeNull()
    expect(wrapper.text()).not.toContain('Join a study board')
    expect(button('Create a study board')).toBeNull()
  })

  it('joins from a link, and explains links that do not work', async () => {
    const wrapper = await visitHome()
    const join = async (link: string) => {
      await wrapper.get('input').setValue(link)
      await wrapper.get('form').trigger('submit')
      await flushPromises()
    }

    await join('hello')
    expect(wrapper.get('[role="alert"]').text()).toContain('doesn’t look like a board link')
    await join('oneboard.example/j/h2c9rt')
    expect(wrapper.get('[role="alert"]').text()).toContain('has ended')
    await join('https://oneboard.example/j/p4n8wd')
    expect(wrapper.text()).toContain('Your active board')
    expect(wrapper.text()).toContain('Active now · 7 peers')
  })

  it('links each past board to its read-only page', async () => {
    const wrapper = await visitHome()
    expect(wrapper.findAll('main ul a').map((link) => link.attributes('href'))).toEqual([
      '/past-boards/b1',
      '/past-boards/b2',
      '/past-boards/b3',
      '/past-boards/b4',
    ])
  })

  it('hides past boards on a first visit', async () => {
    vi.spyOn(boardService, 'getHome').mockResolvedValue({ activeBoard: null, pastBoards: [] })
    const wrapper = await visitHome()
    expect(wrapper.text()).not.toContain('Past boards')
    expect(wrapper.text()).toContain('Join a study board')
  })

  it('offers another try when the boards cannot be loaded', async () => {
    vi.spyOn(boardService, 'getHome').mockRejectedValueOnce(new Error('offline'))
    const wrapper = await visitHome()
    expect(wrapper.text()).toContain('We couldn’t load your boards')
    expect(button('Create a study board')).toBeNull()
    await click('Try again')
    expect(wrapper.text()).toContain('Join a study board')
  })

  it('reads the code from a board link', () => {
    expect(tokenFromLink(' https://oneboard.example/j/p4n8wd?from=chat ')).toBe('p4n8wd')
    for (const wrong of ['', 'p4n8wd', 'oneboard.example', 'oneboard.example/j/']) {
      expect(tokenFromLink(wrong)).toBeNull()
    }
  })
})
