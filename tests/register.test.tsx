import { expect, mock, test } from 'claude-code/testing'

const VIEW = {
  season: 'autumn',
  percent: 63,
  source: 'five_hour',
  label: 'Autumn · 63% of 5-hour limit',
  resetText: 'resets in 1h 12m',
  tip: 'Leaves are turning.',
  svgBand: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>',
  svgPane: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>',
  textArt: [[{ text: '&&', color: '#e07b39' }]],
  textLine: '🍂 ▰▰▰▰▰▰▱▱▱▱ Autumn · 63% of 5-hour limit · resets in 1h 12m',
  alt: 'Bonsai in autumn',
}

const BAND = {
  plugin: 'token-tree',
  component: 'AbovePrompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 10,
    bodyColumns: 80,
    scroll: { offset: 0, bodyRows: 10 },
  },
} as const

function engine(on: any, python: (argv: readonly string[], stdin: string) => any) {
  const sent: string[] = []
  on('session.start', (_: unknown, e: any) => ({ cwd: e.cwd }))
  on('session.usage', () => ({
    value: {
      startedAt: 0,
      context: { window: 200000, percent: 12 },
      rateLimits: [{ kind: 'five_hour', percentUsed: 63, resetsAt: '2026-12-08T11:12:30Z' }],
    },
  }))
  on('process.hookEnv', () => ({ value: { CLAUDE_PLUGIN_ROOT: '/plugin' } }))
  on('process.run', (_: unknown, e: any) => {
    sent.push(e.init?.stdin ?? "")
    return { value: python(e.argv, e.init?.stdin ?? "") }
  })
  mock.store(on, { seed: 42 })
  const clock = mock.clock(on, { now: Date.parse('2026-12-08T10:00:00Z') })

  return { sent, clock }
}

test('the band shows the tree Python drew, on every surface', async ($, on) => {
  const { sent, clock } = engine(on, () => ({
    exitCode: 0,
    stdout: JSON.stringify(VIEW),
    stderr: '',
    isStdoutTruncated: false,
    isStderrTruncated: false,
  }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const request = JSON.parse(sent[0] ?? '{}')
  expect(request.source).toBe('five_hour')
  expect(request.percent).toBe(63)
  expect(request.seed).toBe(42)

  const desktop = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await desktop.find({ type: 'Text', text: /Autumn/ }))?.text).toBe(VIEW.label)
  await desktop.unmount()

  const terminal = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await terminal.find({ type: 'Text', text: /▰/ }))?.text).toBe(VIEW.textLine)
  await terminal.unmount()
})

test('without python the band says so instead of breaking', async ($, on) => {
  const { clock } = engine(on, () => {
    throw new Error('spawn python3 ENOENT')
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const row = await ui.find({ type: 'Text', text: /needs python3/ })
  expect(row?.text).toContain('Token Tree needs python3')
  await ui.unmount()
})
