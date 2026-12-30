import type { PastBoardDetails } from './types'

/** Sample notes and questions for the ended Process scheduling board. */
export const processScheduling: Pick<PastBoardDetails, 'peopleCount' | 'notes' | 'questions'> = {
  peopleCount: 7,
  notes: [
    {
      id: 'n1',
      joinNumber: 1,
      author: 'amber_fox42',
      authorVerified: true,
      mine: false,
      updatedAt: '2026-12-19T16:55:00Z',
      votes: { up: 14, down: 1, mine: 'up' },
      content: [
        {
          type: 'paragraph',
          content: [
            { text: 'Round robin', style: 'bold' },
            {
              text: ' gives every process the same time slice. A slice that is too short wastes time on ',
            },
            { text: 'context switches', style: 'underline' },
            { text: '.' },
          ],
        },
      ],
    },
    {
      id: 'n2',
      joinNumber: 2,
      author: 'teal_finch25',
      authorVerified: true,
      mine: true,
      updatedAt: '2026-12-19T16:58:00Z',
      votes: { up: 5, down: 0 },
      content: [
        { type: 'paragraph', content: [{ text: 'Three queues to remember', style: 'bold' }] },
        {
          type: 'bullets',
          items: [
            [{ text: 'Job queue', style: 'bold' }, { text: ': waiting to be loaded into memory' }],
            [{ text: 'Ready queue', style: 'bold' }, { text: ': waiting for the CPU' }],
            [{ text: 'Device queue', style: 'bold' }, { text: ': waiting for I/O to finish' }],
          ],
        },
      ],
    },
    {
      id: 'n3',
      joinNumber: 3,
      author: 'indigo_owl17',
      authorVerified: true,
      mine: false,
      updatedAt: '2026-12-19T16:18:00Z',
      votes: { up: 11, down: 0 },
      content: [
        { type: 'paragraph', content: [{ text: 'Formulas worth knowing:' }] },
        {
          type: 'bullets',
          items: [
            [{ text: 'turnaround', style: 'code' }, { text: ' is finish minus arrival' }],
            [{ text: 'waiting', style: 'code' }, { text: ' is turnaround minus burst' }],
            [{ text: 'Draw the Gantt chart ' }, { text: 'first', style: 'bold' }],
          ],
        },
      ],
    },
    {
      id: 'n4',
      joinNumber: 4,
      author: 'coral_wren21',
      authorVerified: true,
      mine: false,
      updatedAt: '2026-12-19T14:40:00Z',
      votes: { up: 3, down: 1 },
      content: [
        {
          type: 'paragraph',
          content: [
            {
              text: 'First come, first served is simple, but one long job holds up every short one behind it. That is the ',
            },
            { text: 'convoy effect', style: 'bold' },
            { text: '.' },
          ],
        },
      ],
    },
    {
      id: 'n5',
      joinNumber: 5,
      author: 'rust_heron16',
      authorVerified: true,
      mine: false,
      updatedAt: '2026-12-19T15:00:00Z',
      votes: { up: 6, down: 0 },
      content: [
        {
          type: 'paragraph',
          content: [
            { text: 'Shortest job first', style: 'bold' },
            {
              text: ' has the lowest average waiting time, but the scheduler has to guess how long each job will take.',
            },
          ],
        },
        { type: 'paragraph', content: [{ text: 'Two ways to make the guess:' }] },
        {
          type: 'bullets',
          items: [
            [{ text: 'Average the last few bursts' }],
            [{ text: 'Weight recent bursts more than old ones' }],
          ],
        },
      ],
    },
    {
      id: 'n6',
      joinNumber: 6,
      author: 'olive_moth08',
      authorVerified: false,
      mine: false,
      updatedAt: '2026-12-19T16:00:00Z',
      votes: { up: 8, down: 2 },
      content: [
        {
          type: 'paragraph',
          content: [
            { text: 'With priority scheduling, a low priority job can ' },
            { text: 'starve', style: 'italic' },
            { text: '. ' },
            { text: 'Aging', style: 'bold' },
            { text: ' fixes that by raising the priority of jobs that have waited a long time.' },
          ],
        },
      ],
    },
  ],
  questions: [
    {
      id: 'q1',
      author: 'amber_fox42',
      authorVerified: true,
      createdAt: '2026-12-19T16:42:00Z',
      text: 'Why does a longer time slice make round robin act like first come, first served?',
      votes: { up: 12, down: 1 },
      answers: [
        {
          id: 'a1',
          author: 'indigo_owl17',
          authorVerified: true,
          createdAt: '2026-12-19T16:47:00Z',
          text: 'If the slice is longer than every burst, each process finishes before its turn runs out. Nothing is ever interrupted, so they just run in arrival order.',
          helpful: true,
          votes: { up: 9, down: 0 },
        },
        {
          id: 'a2',
          author: 'olive_moth08',
          authorVerified: false,
          createdAt: '2026-12-19T16:50:00Z',
          text: 'Try it with a slice of 100 and bursts of 5, 8 and 3. The Gantt charts come out the same.',
          helpful: false,
          votes: { up: 4, down: 0 },
        },
      ],
    },
    {
      id: 'q2',
      author: 'slate_otter09',
      authorVerified: true,
      createdAt: '2026-12-19T16:23:00Z',
      text: 'Does aging work with round robin too?',
      votes: { up: 6, down: 0 },
      answers: [],
    },
    {
      id: 'q3',
      author: 'olive_moth08',
      authorVerified: false,
      createdAt: '2026-12-19T16:00:00Z',
      text: 'What happens when two jobs have the same burst time?',
      votes: { up: 4, down: 0 },
      answers: [],
    },
  ],
}
