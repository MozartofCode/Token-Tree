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
    view: {},
  },
} as const

function bonsaiCommand(args: string) {
  return {
    command: 'bonsai',
    args,
    origin: { kind: 'composer' as const },
    presentation: { isFullscreen: false, columns: 80 },
  }
}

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
  on('command.register', () => ({ value: { command: 'bonsai' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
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

const PANE = {
  plugin: 'token-tree',
  component: 'Pane',
  requestId: 'token-tree',
  props: {
    title: 'Bonsai',
    isFocused: false,
    bodyColumns: 40,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 30 },
    view: {},
  },
} as const

function okPython() {
  return () => ({
    exitCode: 0,
    stdout: JSON.stringify(VIEW),
    stderr: '',
    isStdoutTruncated: false,
    isStderrTruncated: false,
  })
}

test('the pane shows the big tree, the tip and the reset time', async ($, on) => {
  const { clock } = engine(on, okPython())
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect((await ui.find({ type: 'Text', text: /Leaves are turning/ }))?.text).toBe(VIEW.tip)
    expect((await ui.find({ type: 'Text', text: /resets in/ }))?.text).toBe(
      'Your limit resets in 1h 12m.',
    )
    await ui.unmount()
  }
})

test('/bonsai hide and show toggle the band', async ($, on) => {
  const { clock } = engine(on, okPython())
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const hidden = await $.command.run(bonsaiCommand('hide'))
  expect(hidden.text).toContain('hidden')
  let ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /Autumn/ })).toBeUndefined()
  await ui.unmount()

  await $.command.run(bonsaiCommand('show'))
  ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /Autumn/ }))?.text).toBe(VIEW.label)
  await ui.unmount()

  const opened = await $.command.run(bonsaiCommand(''))
  expect(opened.text).toBe('Bonsai opened.')
})

test('/bonsai demo walks through every season, then returns to real usage', async ($, on) => {
  const seen: number[] = []
  const { clock } = engine(on, (_argv, stdin) => {
    const request = JSON.parse(stdin)
    if (request.demo) {
      seen.push(request.percent)
    }
    return {
      exitCode: 0,
      stdout: JSON.stringify({ ...VIEW, label: request.demo ? 'demo' : VIEW.label }),
      stderr: '',
      isStdoutTruncated: false,
      isStderrTruncated: false,
    }
  })
  on('ui.toast', () => ({ value: undefined }))
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const started = await $.command.run(bonsaiCommand('demo'))
  expect(started.text).toContain('Demo')
  await clock.advance(40_000)

  expect(seen[0]).toBe(0)
  expect(seen).toContain(100)
  expect(seen[seen.length - 1]).toBe(0) // the reset at the end

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /Autumn/ }))?.text).toBe(VIEW.label)
  await ui.unmount()
})
