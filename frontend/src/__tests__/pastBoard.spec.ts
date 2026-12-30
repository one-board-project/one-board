import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import App from '../App.vue'
import { formatAgo } from '../lib/formatDate'
import { NOTE_SIZE, notePosition } from '../lib/notePosition'
import router from '../router'
import { boardService } from '../services/boards'
import { useAuthStore } from '../stores/auth'

async function visit(path: string) {
  const pinia = createPinia()
  setActivePinia(pinia)
  await useAuthStore().signInWithProvider('github')
  await router.push(path)
  const wrapper = mount(App, { global: { plugins: [pinia, router] } })
  await flushPromises()
  return wrapper
}

/** Wide screens get the canvas, narrow ones the list. */
function setScreen(size: 'wide' | 'narrow') {
  vi.stubGlobal('matchMedia', () => ({
    matches: size === 'wide',
    addEventListener: () => {},
    removeEventListener: () => {},
  }))
}

enableAutoUnmount(afterEach)

describe('past board', () => {
  beforeEach(() => {
    localStorage.clear()
    setScreen('narrow')
  })
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('shows the board and its notes, with the user’s own note first', async () => {
    const wrapper = await visit('/past-boards/b1')
    expect(wrapper.get('h1').text()).toMatch(/CSC311 ·\s*Process scheduling/)
    expect(wrapper.text()).toContain('Ended 19 Dec')
    expect(wrapper.findAll('article h2').map((heading) => heading.text())).toEqual([
      'Your note',
      '@amber_fox42',
      '@indigo_owl17',
      '@coral_wren21',
      '@rust_heron16',
      '@olive_moth08',
    ])
  })

  it('has nothing to edit, and shows votes as text', async () => {
    const wrapper = await visit('/past-boards/b1')
    expect(wrapper.findAll('textarea, [contenteditable]')).toHaveLength(0)
    expect(wrapper.findAll('main input').map((input) => input.attributes('type'))).toEqual([
      'search',
    ])
    expect(wrapper.text()).toMatch(/Upvotes:\s*14/)
    expect(wrapper.findAll('article button')).toHaveLength(0)
  })

  it('searches the notes', async () => {
    const wrapper = await visit('/past-boards/b1')
    await wrapper.get('input[type="search"]').setValue('CONVOY')
    expect(wrapper.findAll('article h2').map((heading) => heading.text())).toEqual([
      '@coral_wren21',
    ])
    expect(wrapper.text()).toContain('1 of 6 notes match')
  })

  it('opens a question to read its answers, and goes back', async () => {
    const wrapper = await visit('/past-boards/b1')
    await wrapper.get('[aria-label="Show questions (3)"]').trigger('click')
    expect(wrapper.get('aside').text()).toContain('This board has ended.')

    await wrapper.get('aside li button').trigger('click')
    expect(wrapper.get('aside').text()).toContain('they just run in arrival order')
    await wrapper.findAll('aside button')[1]!.trigger('click')
    expect(wrapper.findAll('aside li')).toHaveLength(3)
  })

  it('offers Create only when the user has no active board', async () => {
    const create = '[aria-label="Create a study board"]'
    expect((await visit('/past-boards/b1')).find(create).exists()).toBe(true)

    vi.spyOn(boardService, 'getHome').mockResolvedValue({
      activeBoard: { id: 'b9', courseCode: 'CSC1', topic: 'T', peopleCount: 1, link: 'l' },
      pastBoards: [],
    })
    expect((await visit('/past-boards/b2')).find(create).exists()).toBe(false)
  })

  it('opens the create dialog on the homepage', async () => {
    const wrapper = await visit('/past-boards/b1')
    await wrapper.get('[aria-label="Create a study board"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.fullPath).toBe('/')
    expect(document.querySelector('[role="dialog"]')?.textContent).toContain('Create a study board')
  })

  it('shows the canvas with the questions open on a wide screen', async () => {
    setScreen('wide')
    const wrapper = await visit('/past-boards/b1')
    expect(wrapper.find('aside').exists()).toBe(true)
    expect(wrapper.findAll('article')).toHaveLength(6)

    await wrapper.get('[aria-label="Zoom in"]').trigger('click')
    expect(wrapper.get('[role="toolbar"]').text()).toContain('110%')

    // Searching dims the other notes, so the layout stays the same for everyone.
    await wrapper.get('input[type="search"]').setValue('convoy')
    expect(wrapper.findAll('article.opacity-20')).toHaveLength(5)

    await wrapper.get('[aria-label="Expand your note"]').trigger('click')
    await flushPromises()
    const own = document.querySelector('[role="dialog"]')
    expect(own?.textContent).toContain('Your note')
    expect(own?.textContent).toContain('Ready queue')
    // Read-only: the Close button is the only control, without formatting buttons.
    expect(own?.querySelectorAll('button')).toHaveLength(1)

    own?.querySelector('button')?.click()
    await flushPromises()
    await wrapper.get('[aria-label="Expand the note by rust_heron16"]').trigger('click')
    await flushPromises()
    const other = document.querySelector('[role="dialog"]')
    expect(other?.textContent).toContain('@rust_heron16')
    expect(other?.textContent).toMatch(/Upvotes:\s*6/)
  })

  it('gives every note its own place on the canvas', () => {
    const notes = Array.from({ length: 40 }, (_, index) => notePosition(index + 1))
    expect(notePosition(8)).toEqual(notes[7])
    for (const [index, a] of notes.entries()) {
      for (const b of notes.slice(index + 1)) {
        const apart = Math.abs(a.x - b.x) >= NOTE_SIZE || Math.abs(a.y - b.y) >= NOTE_SIZE
        expect(apart).toBe(true)
      }
    }
  })

  it('says how long ago something happened', () => {
    const now = new Date('2026-12-28T12:00:00Z')
    expect(formatAgo('2026-12-28T11:55:00Z', now)).toBe('5m ago')
    expect(formatAgo('2026-12-28T10:00:00Z', now)).toBe('2h ago')
    expect(formatAgo('2026-12-26T12:00:00Z', now)).toBe('2d ago')
    expect(formatAgo('2026-12-10T12:00:00Z', now)).toBe('10 Dec')
  })

  it('shows note text as text, never as HTML', async () => {
    vi.spyOn(boardService, 'getPastBoard').mockResolvedValue({
      id: 'x',
      courseCode: 'CSC401',
      topic: 'Security',
      status: 'ended',
      date: '2026-12-19',
      peopleCount: 1,
      questions: [],
      notes: [
        {
          id: 'n',
          joinNumber: 1,
          author: 'red_kite11',
          authorVerified: false,
          mine: false,
          updatedAt: '2026-12-19T12:00:00Z',
          votes: { up: 0, down: 0 },
          content: [
            {
              type: 'paragraph',
              content: [{ text: '<img src=x onerror=alert(1)>', style: 'bold' }],
            },
          ],
        },
      ],
    })
    const wrapper = await visit('/past-boards/x')
    expect(wrapper.find('article img').exists()).toBe(false)
    expect(wrapper.get('article strong').text()).toBe('<img src=x onerror=alert(1)>')
  })

  it('labels a board the user left, and says when it has no notes', async () => {
    const wrapper = await visit('/past-boards/b2')
    expect(wrapper.text()).toContain('Left 17 Dec')
    expect(wrapper.text()).toContain('Nobody wrote a note')
  })

  it('explains a board that does not exist or was never joined', async () => {
    const wrapper = await visit('/past-boards/unknown')
    expect(wrapper.text()).toContain('We couldn’t find this board')
  })

  it('offers another try when the board cannot be loaded', async () => {
    vi.spyOn(boardService, 'getPastBoard').mockRejectedValueOnce(new Error('offline'))
    const wrapper = await visit('/past-boards/b1')
    expect(wrapper.text()).toContain('We couldn’t load this board')
    await wrapper.get('main button').trigger('click')
    await flushPromises()
    expect(wrapper.get('h1').text()).toContain('Process scheduling')
  })

  it('sends a signed-out visitor to sign in first', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    mount(App, { global: { plugins: [pinia, router] } })
    await router.push('/past-boards/b1')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('sign-in')
  })
})
