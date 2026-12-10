import { expect, mock, test } from 'claude-code/testing'

const VIEW = {
  season: 'autumn',
  percent: 63,
  left: 37,
  source: 'five_hour',
  label: 'Autumn · 37% of your 5-hour limit left',
  resetText: 'resets in 1h 12m',
  tip: 'Leaves are turning.',
  svgBand: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>',
  svgPane: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>',
  textArt: [[{ text: '&&', color: '#e07b39' }]],
  textLine: '🍂 ▰▰▰▰▱▱▱▱▱▱ Autumn · 37% of your 5-hour limit left · resets in 1h 12m',
  statusLine: '🍂 37% ↻ 1h 12m',
  bandText: '37% ↻ 1h 12m',
  hoverText: '37% of your 5-hour limit left · resets in 1h 12m',
  moment: null as null | { kind: string; text: string },
  alt: 'Bonsai in autumn',
}

const MOMENT = { kind: 'season', text: 'Your bonsai turned autumn 🍂 · 37% of your 5-hour limit left' }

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

const HINT = {
  plugin: 'token-tree',
  component: 'SessionMode',
  props: { modes: ['Auto'] },
} as const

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

function bonsaiCommand(args: string) {
  return {
    command: 'bonsai',
    args,
    origin: { kind: 'composer' as const },
    presentation: { isFullscreen: false, columns: 80 },
  }
}

function ran(view: object) {
  return {
    exitCode: 0,
    stdout: JSON.stringify(view),
    stderr: '',
    isStdoutTruncated: false,
    isStderrTruncated: false,
  }
}

type Options = {
  python?: (argv: readonly string[], stdin: string) => any
  store?: Record<string, unknown>
}

function engine(on: any, options: Options = {}) {
  const sent: string[] = []
  const status: (string | undefined)[] = []
  const python = options.python ?? (() => ran(VIEW))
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
    sent.push(e.init?.stdin ?? '')
    return { value: python(e.argv, e.init?.stdin ?? '') }
  })
  mock.store(on, { seed: 42, ...options.store })
  on('command.register', () => ({ value: { command: 'bonsai' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.status', (_: unknown, e: any) => {
    status.push(e.text)
    return { value: undefined }
  })
  on('ui.toast', () => ({ value: undefined }))
  on('prompt.submit', (_: unknown, e: any) => ({ text: e.text }))
  const clock = mock.clock(on, { now: Date.parse('2026-12-08T10:00:00Z') })

  return { sent, status, clock }
}

async function bandText($: any, surface: 'desktop' | 'terminal', pattern: RegExp) {
  const ui = await $.ui.mount({ ...BAND, surface })
  const row = await ui.find({ type: 'Text', text: pattern })
  await ui.unmount()

  return row?.text
}

// the line Token Tree draws in the model row, before the app's labels:
// the season's emoji (drawn larger) and '37% ↻ 1h 12m'
async function hintLine($: any, surface: 'desktop' | 'terminal' = 'desktop') {
  const ui = await $.ui.mount({ ...HINT, surface })
  const row = await ui.find({ type: 'Text', text: /↻|needs python3/ })
  const glyph = await ui.find({ type: 'Text', text: /^(🌸|🌳|🍂|🍁|❄️|🌱)$/u })
  await ui.unmount()

  return row ? `${glyph?.text} ${row.text}` : undefined
}

test('auto: a quiet whisper under the prompt, no band', async ($, on) => {
  const { sent, status, clock } = engine(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const request = JSON.parse(sent[0] ?? '{}')
  expect(request.source).toBe('five_hour')
  expect(request.percent).toBe(63)
  expect(request.seed).toBe(42)
  expect(request.previous).toBe(null)

  expect(await hintLine($)).toBe(VIEW.statusLine)
  expect(await hintLine($, 'terminal')).toBe(VIEW.statusLine)
  // never the app's footer, which would put 'token-tree' beside the tree
  expect(status.every(text => text === undefined)).toBe(true)
  for (const surface of ['desktop', 'terminal'] as const) {
    expect(await bandText($, surface, /37%/)).toBeUndefined()
  }
})

test('auto: a moment shows the tree above the prompt until the next message', async ($, on) => {
  const { clock } = engine(on, { python: () => ran({ ...VIEW, moment: MOMENT }) })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  expect(await bandText($, 'desktop', /↻/)).toBe(VIEW.bandText)
  expect(await bandText($, 'terminal', /↻/)).toBe(VIEW.statusLine)
  expect(await bandText($, 'desktop', /turned autumn/)).toBeUndefined() // no sentence, just numbers

  await $.prompt.submit({ text: 'next task', wait: true, origin: { kind: 'composer' } })
  await clock.settle()
  expect(await bandText($, 'desktop', /↻/)).toBeUndefined()
})

test('auto: a moment fades by itself after five minutes', async ($, on) => {
  let calls = 0
  const { clock } = engine(on, {
    python: () => ran({ ...VIEW, moment: calls++ === 0 ? MOMENT : null }),
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()
  expect(await bandText($, 'desktop', /↻/)).toBe(VIEW.bandText)

  await clock.advance(5 * 60_000 + 1000)
  expect(await bandText($, 'desktop', /↻/)).toBeUndefined()
})

test('the engine is told the previous reading, so it can spot a change', async ($, on) => {
  const { sent, clock } = engine(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()
  await clock.advance(61_000)

  const later = JSON.parse(sent[sent.length - 1] ?? '{}')
  expect(later.previous).toEqual({ season: 'autumn', percent: 63, source: 'five_hour' })
})

test('a 1.1 "band" style folds back into the default', async ($, on) => {
  const { status, clock } = engine(on, { store: { style: 'band' } })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()
  expect(await hintLine($)).toBe(VIEW.statusLine)
  expect(await bandText($, 'desktop', /↻/)).toBeUndefined() // no always-on band any more
})

test('a 1.1 "whisper" style folds back into the default', async ($, on) => {
  const { status, clock } = engine(on, { store: { style: 'whisper' } })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()
  expect(await hintLine($)).toBe(VIEW.statusLine)
  expect(await bandText($, 'desktop', /↻/)).toBeUndefined() // no always-on band any more
})

test('hide turns everything off and show brings auto back', async ($, on) => {
  const { status, clock } = engine(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  await $.command.run(bonsaiCommand('hide'))
  expect(await hintLine($)).toBeUndefined()

  const shown = await $.command.run(bonsaiCommand('show'))
  expect(shown.text).toContain('Token Tree is on')
  expect(await hintLine($)).toBe(VIEW.statusLine)

  const old = await $.command.run(bonsaiCommand('style band'))
  expect(old.text).toContain('Usage')
})

test('a hidden band from 1.0 carries over as off', async ($, on) => {
  const { status, clock } = engine(on, { store: { bandHidden: true } })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  expect(status.filter(s => s !== undefined)).toEqual([])
  expect(await bandText($, 'desktop', /Autumn/)).toBeUndefined()
})

test('without python the whisper says so instead of breaking', async ($, on) => {
  const { status, clock } = engine(on, {
    python: () => {
      throw new Error('spawn python3 ENOENT')
    },
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  expect(await hintLine($)).toBe('🌱 needs python3')
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /needs python3/ }))?.text).toContain('Token Tree needs python3')
  await ui.unmount()
})

test('the pane shows what is left, the reset time and the tip', async ($, on) => {
  const { clock } = engine(on)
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
  expect((await $.command.run(bonsaiCommand(''))).text).toBe('Bonsai opened.')
})

test('/bonsai demo shows the band, walks every season, then returns', async ($, on) => {
  const seen: number[] = []
  const { clock } = engine(on, {
    python: (_argv, stdin) => {
      const request = JSON.parse(stdin)
      if (request.demo) {
        seen.push(request.percent)
      }
      return ran({ ...VIEW, bandText: request.demo ? 'demo tree' : VIEW.bandText })
    },
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const started = await $.command.run(bonsaiCommand('demo'))
  expect(started.text).toContain('Demo')
  expect(await bandText($, 'desktop', /demo tree/)).toBe('demo tree')

  await clock.advance(40_000)
  expect(seen[0]).toBe(0)
  expect(seen).toContain(100)
  expect(seen[seen.length - 1]).toBe(0) // the reset at the end
  expect(await bandText($, 'desktop', /demo tree/)).toBeUndefined() // back to auto
})

test('the model row pushes the tree left by the width of the pane', async ($, on) => {
  const { clock } = engine(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const beside = await $.ui.mount({
    plugin: 'token-tree',
    component: 'BesidePrompt',
    surface: 'desktop',
    props: { maxColumns: 10, floatRows: 4, floatColumns: 100, isWorking: false, view: {} },
  } as any)
  await beside.unmount()

  const ui = await $.ui.mount({ ...HINT, surface: 'desktop' })
  const boxes = await ui.findAll({ type: 'Box' })
  await ui.unmount()
  // 100 columns, less margins (10), labels (24), the line (14 + 2) and slack (4)
  expect(boxes.some((box: any) => box.props?.width === 46)).toBe(true)
})
