import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { TreeView } from '../types'

// Thin shell: it gathers the usage numbers, asks the Python engine (../engine)
// for the tree, caches the answer and draws it. All tree logic is in Python.

const REFRESH_MS = 60_000
const HELP = 'Usage: /bonsai (open the tree), /bonsai demo (watch every season), /bonsai hide, /bonsai show'
const DEMO_STEPS = [0, 6, 12, 18, 24, 30, 36, 42, 48, 54, 60, 66, 72, 78, 84, 90, 94, 97, 100]
const DEMO_STEP_MS = 1300

// Bump the shape tag whenever TreeView's fields change, so a value an older
// version stored (it outlives a hot reload) is declined instead of misread.
const view = atom({ plugin: 'token-tree', key: 'view' } as const, null, { shape: 'view-2' })
const error = atom({ plugin: 'token-tree', key: 'error' } as const, null)
const bandHidden = atom({ plugin: 'token-tree', key: 'bandHidden' } as const, false)

const PANE = 'token-tree'
const PANE_TITLE = 'Bonsai'

const LAUNCHER =
  "import os,runpy,sys;sys.path.insert(0,os.environ['CLAUDE_PLUGIN_ROOT']);" +
  "runpy.run_module('engine.bonsai',run_name='__main__')"

type Request = {
  percent: number | null
  source: 'five_hour' | 'context'
  resetsAt: string | null
  now: number
  seed: number
  celebrate: boolean
  demo?: boolean
}

// module state: starts over on a hot reload, which is fine for a cache
let lastKey = ''
let lastFiveHour: number | null = null
let inFlight: Promise<void> | null = null
let python: string | null = null
let demoTimer: { cancel: () => void } | null = null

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

async function refresh($: EngineInterface, force = false): Promise<void> {
  if (demoTimer) {
    return // the demo owns the tree until it ends
  }
  const usage = await $.session.usage()
  const now = await $.clock.now()
  const limit = usage.rateLimits.find(r => r.kind === 'five_hour')
  const request: Request = limit
    ? {
        percent: limit.percentUsed,
        source: 'five_hour',
        resetsAt: limit.resetsAt ?? null,
        now,
        seed: 0,
        celebrate: false,
      }
    : {
        percent: usage.context.percent ?? null,
        source: 'context',
        resetsAt: null,
        now,
        seed: 0,
        celebrate: false,
      }

  // a big drop in the 5-hour figure means the window reset: celebrate
  if (limit && lastFiveHour !== null && lastFiveHour - limit.percentUsed >= 25) {
    request.celebrate = true
  }
  if (limit) {
    lastFiveHour = limit.percentUsed
  }

  const pct = request.percent === null ? 'none' : Math.round(request.percent * 10)
  const key = `${request.source}:${pct}:${Math.floor(now / 60_000)}:${request.celebrate}`
  if (!force && key === lastKey) {
    return
  }
  lastKey = key
  request.seed = await seedFor($)

  try {
    const answer = await runEngine($, request)
    await update($, view, () => answer)
    await update($, error, () => null)
  } catch (err) {
    await update($, error, () => String(err instanceof Error ? err.message : err))
  }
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
  }
  try {
    const answer = await runEngine($, request)
    await update($, view, () => answer)
  } catch (err) {
    await update($, error, () => String(err instanceof Error ? err.message : err))
  }
}

async function startDemo($: EngineInterface): Promise<void> {
  demoTimer?.cancel()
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
      demoTimer?.cancel()
      demoTimer = null
      lastKey = ''
      void refreshSoon($, true)
      $.ui.toast('Demo finished. Your bonsai shows your real usage again.')
    }
  })
}

async function openPane($: EngineInterface): Promise<void> {
  await $.ui.open({ id: PANE, title: PANE_TITLE })
}

async function setBandHidden($: EngineInterface, hidden: boolean): Promise<void> {
  await $.store.set('bandHidden', hidden)
  await update($, bandHidden, () => hidden)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    await $.command.register({
      name: 'bonsai',
      description: 'Open your Token Tree bonsai; demo plays every season; hide/show the band',
      argumentHint: '[demo|hide|show]',
    })
    const hidden = (await $.store.get('bandHidden')) === true
    await update($, bandHidden, () => hidden)
    void refreshSoon($, true)
    $.clock.every(REFRESH_MS, () => void refreshSoon($))

    return started
  })

  on('command.run', { command: 'bonsai' }, async ($, e) => {
    const arg = e.args.trim().toLowerCase()
    if (arg === 'hide') {
      await setBandHidden($, true)

      return { text: 'Bonsai hidden from above the prompt. /bonsai show brings it back.' }
    }
    if (arg === 'show') {
      await setBandHidden($, false)

      return { text: 'Bonsai is back above the prompt.' }
    }
    if (arg === 'demo') {
      await openPane($)
      await startDemo($)

      return {
        text: 'Demo: a whole 5-hour window in about 30 seconds. Watch the band and the pane.',
      }
    }
    if (arg !== '') {
      return { text: HELP }
    }
    await refreshSoon($, true)
    await openPane($)

    return { text: 'Bonsai opened.' }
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

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey || (await read($, bandHidden))) {
      return next(e)
    }
    const ui = $.ui.resolve(e)
    const { Box, Button, Text } = ui
    const tree = await read($, view)
    const problem = await read($, error)

    if (!tree) {
      return problem ? (
        <Text dimColor>🌱 Token Tree needs python3 to grow ({problem})</Text>
      ) : (
        <Text dimColor>🌱 Token Tree is sprouting…</Text>
      )
    }

    const open = (
      <Button key="open" label="Open" dimColor onPress={() => openPane($)} />
    )

    if (!('Svg' in ui) || e.surface === 'terminal') {
      return (
        <Box flexDirection="row" gap={1}>
          <Text dimColor>{tree.textLine}</Text>
          {open}
        </Box>
      )
    }
    const { Svg } = ui

    return (
      <Box flexDirection="row" alignItems="center" gap={1}>
        <Svg source={tree.svgBand} alt={tree.alt} width={28} height={28} />
        <Text>{tree.label}</Text>
        {tree.resetText !== '' && <Text dimColor>· {tree.resetText}</Text>}
        {open}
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
              : 'It appears after Claude\'s first reply.'}
          </Text>
        </Box>
      )
    }

    const details = (
      <Box flexDirection="column" gap={1}>
        <Progress
          label={tree.source === 'five_hour' ? '5-hour limit used' : 'Context window used'}
          value={Math.min(100, tree.percent)}
          max={100}
          valueText={`${tree.percent}%`}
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
