import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Moment, Style, TreeView } from '../types'

// Thin shell: it gathers the usage numbers, asks the Python engine (../engine)
// for the tree, caches the answer and draws it. All tree logic is in Python,
// including when a change deserves a highlight (engine/moments.py).
//
// What shows:
//   every day   a chip in the season's colour beside the model name under the
//               message box: '🍂 37% ↻ 1h 12m'
//   a change    the chip lights up when the season moves forward or the limit
//               resets (the engine decides), until the next message or 5 minutes
//   /bonsai     the large tree in a side pane
// /bonsai hide hides the chip; /bonsai show brings it back.

const REFRESH_MS = 60_000
const MOMENT_MS = 5 * 60_000
const HELP =
  'Usage: /bonsai (open the tree) · /bonsai demo (every season in 30 seconds) · ' +
  '/bonsai icon (just the tree) · /bonsai hide · /bonsai show'
const DEMO_STEPS = [0, 6, 12, 18, 24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90, 94, 97, 100]
const DEMO_STEP_MS = 1300

// Bump a shape tag whenever its value's fields change, so a value an older
// version stored (it outlives a hot reload) is declined instead of misread.
const view = atom({ plugin: 'token-tree', key: 'view' } as const, null, { shape: 'view-5' })
const error = atom({ plugin: 'token-tree', key: 'error' } as const, null)
const style = atom({ plugin: 'token-tree', key: 'style' } as const, 'auto')
const moment = atom({ plugin: 'token-tree', key: 'moment' } as const, null, { shape: 'moment-1' })
const demo = atom({ plugin: 'token-tree', key: 'demo' } as const, false)
const PANE = 'token-tree'
const PANE_TITLE = 'Bonsai'

const LAUNCHER =
  "import os,runpy,sys;sys.path.insert(0,os.environ['CLAUDE_PLUGIN_ROOT']);" +
  "runpy.run_module('engine.bonsai',run_name='__main__')"

type Previous = { season: string; percent: number; source: string }

type Request = {
  percent: number | null
  source: 'five_hour' | 'context'
  resetsAt: string | null
  now: number
  seed: number
  celebrate: boolean
  demo?: boolean
  previous: Previous | null
}

// module state: starts over on a hot reload, which is fine for a cache
let lastKey = ''
let previous: Previous | null = null
let inFlight: Promise<void> | null = null
let python: string | null = null
let demoTimer: { cancel: () => void } | null = null
let momentTimer: { cancel: () => void } | null = null

async function seedFor($: EngineInterface): Promise<number> {
  const stored = await $.store.get('seed')
  if (typeof stored === 'number') {
    return stored
  }
  // every person gets their own tree, kept across sessions
  const seed = 1 + Math.floor(Math.random() * 9999)
  await $.store.set('seed', seed)

  return seed
}

async function runEngine($: EngineInterface, request: Request): Promise<TreeView> {
  const env = await $.process.hookEnv()
  const stdin = JSON.stringify(request)
  const candidates = python ? [python] : ['python3', 'python']
  let lastProblem = 'python3 was not found'
  for (const exe of candidates) {
    try {
      const ran = await $.process.run([exe, '-I', '-c', LAUNCHER], {
        stdin,
        env,
        timeoutMs: 15_000,
      })
      const answer = JSON.parse(ran.stdout || '{}')
      if (ran.exitCode !== 0 || answer.error) {
        lastProblem = answer.error ?? ran.stderr.slice(0, 300)
        continue
      }
      python = exe

      return answer as TreeView
    } catch (err) {
      lastProblem = String(err).slice(0, 300)
    }
  }
  throw new Error(lastProblem)
}

// The whisper: the status row under the prompt, in auto and whisper styles.
// The everyday line is drawn by the plugin itself in the model row under the
// prompt (SessionMode), with no name beside it. The app's
// footer status ($.ui.status) labels every entry with the plugin's name, so it
// is only ever cleared, in case an older version left a line there.
async function applyStatus($: EngineInterface): Promise<void> {
  $.ui.status(undefined)
}

async function whisperLine($: EngineInterface): Promise<string | null> {
  if ((await read($, style)) === 'off') {
    return null
  }
  const tree = await read($, view)
  if (tree) {
    return tree.statusLine
  }
  return (await read($, error)) ? '🌱 needs python3' : null
}

async function clearMoment($: EngineInterface): Promise<void> {
  momentTimer?.cancel()
  momentTimer = null
  if ((await read($, moment)) !== null) {
    await update($, moment, () => null)
  }
}

async function showMoment($: EngineInterface, next: Moment): Promise<void> {
  await update($, moment, () => next)
  momentTimer?.cancel()
  momentTimer = $.clock.after(MOMENT_MS, () => void clearMoment($))
}

async function refresh($: EngineInterface, force = false): Promise<void> {
  if (demoTimer) {
    return // the demo owns the tree until it ends
  }
  const usage = await $.session.usage()
  const now = await $.clock.now()
  const live = usage.rateLimits.find(r => r.kind === 'five_hour')
  if (live) {
    await $.store.set('lastLimit', { percentUsed: live.percentUsed, resetsAt: live.resetsAt ?? null })
  }
  // a new session hears no limit until Claude's first reply: show the last one
  // seen, or a fresh window if that one has already reset
  const limit = live ?? (await lastLimit($, now))
  const request: Request = limit
    ? {
        percent: limit.percentUsed,
        source: 'five_hour',
        resetsAt: limit.resetsAt ?? null,
        now,
        seed: 0,
        celebrate: false,
        previous,
      }
    : {
        percent: usage.context.percent ?? null,
        source: 'context',
        resetsAt: null,
        now,
        seed: 0,
        celebrate: false,
        previous,
      }

  const pct = request.percent === null ? 'none' : Math.round(request.percent * 10)
  const key = `${request.source}:${pct}:${Math.floor(now / 60_000)}`
  if (!force && key === lastKey) {
    return
  }
  lastKey = key
  request.seed = await seedFor($)

  try {
    const answer = await runEngine($, request)
    await update($, view, () => answer)
    await update($, error, () => null)
    if (request.percent !== null) {
      previous = { season: answer.season, percent: answer.percent, source: answer.source }
    }
    if (answer.moment) {
      await showMoment($, answer.moment)
    }
  } catch (err) {
    await update($, error, () => String(err instanceof Error ? err.message : err))
  }
  await applyStatus($)
}

type StoredLimit = { percentUsed: number; resetsAt: string | null }

async function lastLimit($: EngineInterface, now: number): Promise<StoredLimit | undefined> {
  const stored = await $.store.get('lastLimit')
  if (typeof stored !== 'object' || stored === null) {
    return undefined
  }
  const { percentUsed, resetsAt } = stored as Partial<StoredLimit>
  if (typeof percentUsed !== 'number') {
    return undefined
  }
  const resetMs = typeof resetsAt === 'string' ? Date.parse(resetsAt) : NaN
  if (!Number.isNaN(resetMs) && resetMs <= now) {
    return { percentUsed: 0, resetsAt: null } // that window has reset since
  }
  return { percentUsed, resetsAt: typeof resetsAt === 'string' ? resetsAt : null }
}

// one refresh at a time; later callers share the one in flight
function refreshSoon($: EngineInterface, force = false): Promise<void> {
  if (!inFlight) {
    inFlight = refresh($, force).finally(() => {
      inFlight = null
    })
  }

  return inFlight
}

async function showDemoStep($: EngineInterface, percent: number, celebrate: boolean): Promise<void> {
  const now = await $.clock.now()
  const left = (1 - percent / 100) * 5 * 3_600_000
  const request: Request = {
    percent,
    source: 'five_hour',
    resetsAt: new Date(now + left).toISOString(),
    now,
    seed: await seedFor($),
    celebrate,
    demo: true,
    previous: null,
  }
  try {
    const answer = await runEngine($, request)
    await update($, view, () => answer)
  } catch (err) {
    await update($, error, () => String(err instanceof Error ? err.message : err))
  }
  await applyStatus($)
}

async function endDemo($: EngineInterface): Promise<void> {
  demoTimer?.cancel()
  demoTimer = null
  await update($, demo, () => false)
  lastKey = ''
  await refreshSoon($, true)
  $.ui.toast('Demo finished. Your bonsai shows your real usage again.')
}

async function startDemo($: EngineInterface): Promise<void> {
  demoTimer?.cancel()
  await clearMoment($)
  await update($, demo, () => true)
  let step = 0
  await showDemoStep($, 0, false)
  demoTimer = $.clock.every(DEMO_STEP_MS, () => {
    step += 1
    if (step < DEMO_STEPS.length) {
      void showDemoStep($, DEMO_STEPS[step] ?? 100, false)
      return
    }
    if (step === DEMO_STEPS.length) {
      void showDemoStep($, 0, true) // the window resets: petals fall
      return
    }
    if (step > DEMO_STEPS.length + 3) {
      void endDemo($)
    }
  })
}

async function openPane($: EngineInterface): Promise<void> {
  await $.ui.open({ id: PANE, title: PANE_TITLE })
}

async function setStyle($: EngineInterface, next: Style): Promise<void> {
  // icon mode lasts for this session only, so every new session starts with
  // the numbers; hidden or shown is remembered across sessions
  if (next !== 'icon') {
    await $.store.set('style', next)
  }
  await update($, style, () => next)
  if (next === 'off') {
    await clearMoment($)
  }
  await applyStatus($)
}

async function loadStyle($: EngineInterface): Promise<void> {
  // only 'off' is kept across sessions (icon mode is for one session; 1.3.0
  // stored it, and it folds back into the default); 1.0's bandHidden flag
  // carries over as off, and 1.1's other styles (whisper, band) fold back too
  const stored = await $.store.get('style')
  const hidden = stored === 'off' || (stored === undefined && (await $.store.get('bandHidden')) === true)
  await update($, style, () => (hidden ? 'off' : 'auto'))
}

const SHOWN_TEXT =
  'Token Tree is on: a chip beside the model name that lights up when the season changes or your limit resets.'
const HIDDEN_TEXT = 'Token Tree is hidden. /bonsai still opens the tree, and /bonsai show brings it back.'
const ICON_TEXT =
  'Token Tree shows just the tree beside the model name for this session; it lights up on a change. /bonsai opens the numbers, /bonsai show brings the chip back.'

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    await $.command.register({
      name: 'bonsai',
      description: 'Open your Token Tree bonsai; demo plays every season; hide or show it',
      argumentHint: '[demo|icon|hide|show]',
    })
    await loadStyle($)
    void refreshSoon($, true)
    $.clock.every(REFRESH_MS, () => void refreshSoon($))

    return started
  })

  on('command.run', { command: 'bonsai' }, async ($, e) => {
    const first = e.args.trim().toLowerCase().split(/\s+/).filter(Boolean)[0]
    if (first === 'hide') {
      await setStyle($, 'off')
      return { text: HIDDEN_TEXT }
    }
    if (first === 'icon') {
      await setStyle($, 'icon')
      return { text: ICON_TEXT }
    }
    if (first === 'show') {
      await setStyle($, 'auto')
      return { text: SHOWN_TEXT }
    }
    if (first === 'demo') {
      await openPane($)
      await startDemo($)
      return {
        text: 'Demo: a whole 5-hour window in about 30 seconds. Watch the chip under the message box and the pane.',
      }
    }
    if (first !== undefined) {
      return { text: HELP }
    }
    await refreshSoon($, true)
    await openPane($)

    return { text: 'Bonsai opened.' }
  })

  // a moment lasts until the person's next message (or five minutes)
  on('prompt.submit', async ($, e, next) => {
    void clearMoment($)

    return next(e)
  })

  on('turn.complete', async ($, e, next) => {
    const done = await next(e)
    void refreshSoon($)

    return done
  })

  on('session.state', async ($, e, next) => {
    const result = await next(e)
    if (e.status === 'idle') {
      void refreshSoon($)
    }

    return result
  })

  // Under the prompt, in the model row, just before the app's own labels
  // (Opus 5.5 · Medium · Auto): a chip in the season's colour with the emoji
  // and '37% ↻ 1h 12m'. That group of labels is the one spot under the prompt
  // that looks the same in every version and window size. On a change (a new
  // season, a reset) or during the demo the chip lights up until the next
  // message or five minutes. The terminal draws the plain line.
  on('ui.render', { component: 'SessionMode' }, async ($, e, next) => {
    const line = await whisperLine($)
    if (!line) {
      return next(e)
    }
    const { Box, Text } = $.ui.resolve(e)
    const tree = await read($, view)
    const current = await read($, style)
    const isLit = tree !== null && ((await read($, demo)) || (await read($, moment)) !== null)
    const [glyph, ...rest] = line.split(' ')

    // /bonsai icon: just the season's tree, tinted only while it is lit
    if (current === 'icon') {
      return (
        <Box flexDirection="row" alignItems="center" gap={2}>
          {isLit && tree && e.surface !== 'terminal'
            ? <Text backgroundColor={tree.chipColorLit}>{` ${glyph} `}</Text>
            : <Text bold={isLit}>{glyph}</Text>}
          {await next(e)}
        </Box>
      )
    }

    // before any reading at all (a new account, no limit and no context yet):
    // a quiet sprout, with no tint and no placeholder dots
    if (tree && tree.bandText === '') {
      return (
        <Box flexDirection="row" gap={2}>
          <Text dimColor>{glyph}</Text>
          {await next(e)}
        </Box>
      )
    }

    if (e.surface === 'terminal' || !tree) {
      return (
        <Box flexDirection="row" gap={2}>
          <Text dimColor={!isLit} bold={isLit}>{line}</Text>
          {await next(e)}
        </Box>
      )
    }

    const tint = isLit ? tree.chipColorLit : tree.chipColor

    return (
      <Box flexDirection="row" alignItems="center" gap={2}>
        <Box flexDirection="row" alignItems="center">
          {/* the app ignores a Box's background in this row, so the tint is
              painted on the text itself, padded with a space each side */}
          <Text backgroundColor={tint} color={tree.color} weight={isLit ? 'semibold' : 'medium'} tabular>
            {` ${glyph} ${rest.join(' ')} `}
          </Text>
        </Box>
        {await next(e)}
      </Box>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const ui = $.ui.resolve(e)
    const { Box, Progress, Text } = ui
    const tree = await read($, view)
    const problem = await read($, error)

    if (!tree) {
      return (
        <Box flexDirection="column" gap={1}>
          <Text>🌱 Your bonsai is sprouting.</Text>
          <Text dimColor>
            {problem
              ? `Token Tree needs python3 to draw the tree: ${problem}`
              : "It appears after Claude's first reply."}
          </Text>
        </Box>
      )
    }

    const details = (
      <Box flexDirection="column" gap={1}>
        <Progress
          label={tree.source === 'five_hour' ? '5-hour limit left' : 'Context window left'}
          value={Math.max(0, Math.min(100, tree.left))}
          max={100}
          valueText={`${tree.left}%`}
        />
        {tree.resetText !== '' && <Text dimColor>Your limit {tree.resetText}.</Text>}
        <Text>{tree.tip}</Text>
        {tree.source === 'context' && (
          <Text dimColor>
            No plan limit reported for this account, so the tree follows the context window.
          </Text>
        )}
      </Box>
    )

    if (!('Svg' in ui) || e.surface === 'terminal') {
      return (
        <Box flexDirection="column" gap={1}>
          <Text bold>{tree.label}</Text>
          <Box flexDirection="column">
            {tree.textArt.map(row => (
              <Text>
                {row.map(run =>
                  run.color ? <Text color={run.color}>{run.text}</Text> : run.text,
                )}
              </Text>
            ))}
          </Box>
          {details}
        </Box>
      )
    }
    const { Svg } = ui
    const width = Math.max(160, Math.min(320, (e.props.bodyColumns ?? 40) * 8))

    return (
      <Box flexDirection="column" gap={1}>
        <Text bold>{tree.label}</Text>
        <Svg source={tree.svgPane} alt={tree.alt} width={width} height={width} isInteractive />
        {details}
      </Box>
    )
  })
}
