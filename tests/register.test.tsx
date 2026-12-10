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
  color: '#e07b39',
  chipColor: '#e07b3926',
  chipColorLit: '#e07b394d',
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
  usage?: unknown
}

function engine(on: any, options: Options = {}) {
  const sent: string[] = []
  const status: (string | undefined)[] = []
  const python = options.python ?? (() => ran(VIEW))
  on('session.start', (_: unknown, e: any) => ({ cwd: e.cwd }))
  on('session.usage', () => ({
    value: options.usage ?? {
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

// whether the line under the prompt is lit (a change, or the demo)
async function isLit($: any) {
  const ui = await $.ui.mount({ ...HINT, surface: 'desktop' })
  const lit = await ui.find({ type: 'Text', text: /↻/ })
  await ui.unmount()

  return lit?.props?.weight === 'semibold' && lit?.props?.color === VIEW.color
}

// nothing is ever drawn above the prompt
async function bandIsEmpty($: any) {
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const found = await ui.find({ type: 'Text', text: /↻|%/ })
  await ui.unmount()

  return found === undefined
}

// the line Token Tree draws in the model row, before the app's labels:
// the season's emoji (drawn larger) and '37% ↻ 1h 12m'
async function hintLine($: any, surface: 'desktop' | 'terminal' = 'desktop') {
  const ui = await $.ui.mount({ ...HINT, surface })
  const row = await ui.find({ type: 'Text', text: /↻|needs python3/ })
  await ui.unmount()

  return row?.text.trim() // the desktop chip pads its text with a space each side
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
  expect(await isLit($)).toBe(false)
  expect(await bandIsEmpty($)).toBe(true)
})

test('a change lights the line under the prompt until the next message', async ($, on) => {
  const { clock } = engine(on, { python: () => ran({ ...VIEW, moment: MOMENT }) })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  expect(await isLit($)).toBe(true)
  expect(await bandIsEmpty($)).toBe(true) // the line lights up; nothing appears above the box

  await $.prompt.submit({ text: 'next task', wait: true, origin: { kind: 'composer' } })
  await clock.settle()
  expect(await isLit($)).toBe(false)
})

test('the highlight fades by itself after five minutes', async ($, on) => {
  let calls = 0
  const { clock } = engine(on, {
    python: () => ran({ ...VIEW, moment: calls++ === 0 ? MOMENT : null }),
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()
  expect(await isLit($)).toBe(true)

  await clock.advance(5 * 60_000 + 1000)
  expect(await isLit($)).toBe(false)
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
  expect(await bandIsEmpty($)).toBe(true) // no always-on band any more
})

test('a 1.1 "whisper" style folds back into the default', async ($, on) => {
  const { status, clock } = engine(on, { store: { style: 'whisper' } })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()
  expect(await hintLine($)).toBe(VIEW.statusLine)
  expect(await bandIsEmpty($)).toBe(true) // no always-on band any more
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
  expect(await hintLine($)).toBeUndefined()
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

test('/bonsai demo lights the line, walks every season, then returns', async ($, on) => {
  const seen: number[] = []
  const { clock } = engine(on, {
    python: (_argv, stdin) => {
      const request = JSON.parse(stdin)
      if (request.demo) {
        seen.push(request.percent)
      }
      return ran(VIEW)
    },
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const started = await $.command.run(bonsaiCommand('demo'))
  expect(started.text).toContain('Demo')
  expect(await isLit($)).toBe(true)

  await clock.advance(40_000)
  expect(seen[0]).toBe(0)
  expect(seen).toContain(100)
  expect(seen[seen.length - 1]).toBe(0) // the reset at the end
  expect(await isLit($)).toBe(false) // back to normal
})

test('the line is a chip in the season colour beside the model, brighter on a change', async ($, on) => {
  const { clock } = engine(on, { python: () => ran({ ...VIEW, moment: MOMENT }) })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const lit = await $.ui.mount({ ...HINT, surface: 'desktop' })
  const chips = await lit.findAll({ type: 'Text' })
  await lit.unmount()
  expect(chips.some((text: any) => text.props?.backgroundColor === VIEW.chipColorLit)).toBe(true)

  await $.prompt.submit({ text: 'next task', wait: true, origin: { kind: 'composer' } })
  await clock.settle()
  const quiet = await $.ui.mount({ ...HINT, surface: 'desktop' })
  const calm = await quiet.findAll({ type: 'Text' })
  await quiet.unmount()
  expect(calm.some((text: any) => text.props?.backgroundColor === VIEW.chipColor)).toBe(true)
})

test('/bonsai icon shows just the tree, lit on a change', async ($, on) => {
  const { clock } = engine(on, { python: () => ran({ ...VIEW, moment: MOMENT }) })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const answer = await $.command.run(bonsaiCommand('icon'))
  expect(answer.text).toContain('just the tree')
  expect(await hintLine($)).toBeUndefined() // no numbers

  const lit = await $.ui.mount({ ...HINT, surface: 'desktop' })
  const tree = await lit.find({ type: 'Text', text: /🍂/ })
  await lit.unmount()
  expect(tree?.text.trim()).toBe('🍂')
  expect(tree?.props?.backgroundColor).toBe(VIEW.chipColorLit)

  await $.prompt.submit({ text: 'next task', wait: true, origin: { kind: 'composer' } })
  await clock.settle()
  const quiet = await $.ui.mount({ ...HINT, surface: 'desktop' })
  const calm = await quiet.find({ type: 'Text', text: /🍂/ })
  await quiet.unmount()
  expect(calm?.props?.backgroundColor).toBeUndefined()

  expect((await $.command.run(bonsaiCommand('show'))).text).toContain('Token Tree is on')
  expect(await hintLine($)).toBe(VIEW.statusLine)
})

test('icon mode lasts one session: a new session starts with the numbers', async ($, on) => {
  const { clock } = engine(on, { store: { style: 'icon' } }) // as 1.3.0 left it
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()
  expect(await hintLine($)).toBe(VIEW.statusLine)
})

test('a new session shows the last limit seen before its first reply', async ($, on) => {
  const { sent, clock } = engine(on, {
    store: { lastLimit: { percentUsed: 21, resetsAt: '2026-12-08T12:00:00Z' } },
    usage: { startedAt: 0, context: { window: 200000 }, rateLimits: [] },
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const request = JSON.parse(sent[0] ?? '{}')
  expect(request.source).toBe('five_hour')
  expect(request.percent).toBe(21)
  expect(request.resetsAt).toBe('2026-12-08T12:00:00Z')
})

test('a stored limit whose window has reset shows a fresh window', async ($, on) => {
  const { sent, clock } = engine(on, {
    store: { lastLimit: { percentUsed: 80, resetsAt: '2026-12-08T09:00:00Z' } },
    usage: { startedAt: 0, context: { window: 200000 }, rateLimits: [] },
  })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const request = JSON.parse(sent[0] ?? '{}')
  expect(request.percent).toBe(0)
  expect(request.resetsAt).toBe(null)
})

test('before any reading the row shows a plain sprout, no tint or dots', async ($, on) => {
  const { clock } = engine(on, { python: () => ran({ ...VIEW, statusLine: '🌱 …', bandText: '' }) })
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })
  await clock.settle()

  const ui = await $.ui.mount({ ...HINT, surface: 'desktop' })
  const texts = await ui.findAll({ type: 'Text' })
  await ui.unmount()
  expect(texts.some((t: any) => t.text === '🌱')).toBe(true)
  expect(texts.some((t: any) => /…/.test(t.text ?? ''))).toBe(false)
  expect(texts.some((t: any) => t.props?.backgroundColor)).toBe(false)
})
