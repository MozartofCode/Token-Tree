import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { TreeView } from '../types'

// Thin shell: it gathers the usage numbers, asks the Python engine (../engine)
// for the tree, caches the answer and draws it. All tree logic is in Python.

const REFRESH_MS = 60_000

// Bump the shape tag whenever TreeView's fields change, so a value an older
// version stored (it outlives a hot reload) is declined instead of misread.
const view = atom({ plugin: 'token-tree', key: 'view' } as const, null, { shape: 'view-1' })
const error = atom({ plugin: 'token-tree', key: 'error' } as const, null)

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
}

// module state: starts over on a hot reload, which is fine for a cache
let lastKey = ''
let lastFiveHour: number | null = null
let inFlight: Promise<void> | null = null
let python: string | null = null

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

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    void refreshSoon($, true)
    $.clock.every(REFRESH_MS, () => void refreshSoon($))

    return started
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
    if (e.props.hasSurvey) {
      return next(e)
    }
    const ui = $.ui.resolve(e)
    const { Box, Text } = ui
    const tree = await read($, view)
    const problem = await read($, error)

    if (!tree) {
      return problem ? (
        <Text dimColor>🌱 Token Tree needs python3 to grow ({problem})</Text>
      ) : (
        <Text dimColor>🌱 Token Tree is sprouting…</Text>
      )
    }

    if (!('Svg' in ui) || e.surface === 'terminal') {
      return <Text dimColor>{tree.textLine}</Text>
    }
    const { Svg } = ui

    return (
      <Box flexDirection="row" alignItems="center" gap={1}>
        <Svg source={tree.svgBand} alt={tree.alt} width={28} height={28} />
        <Text>{tree.label}</Text>
        {tree.resetText !== '' && <Text dimColor>· {tree.resetText}</Text>}
      </Box>
    )
  })
}
