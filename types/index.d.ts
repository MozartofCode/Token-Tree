/** A moment worth showing the tree for: a new season, or the limit resetting. */
export type Moment = { kind: 'season' | 'reset'; text: string }

/** Whether Token Tree shows itself: 'auto' (the default) or 'off' (/bonsai hide). */
export type Style = 'auto' | 'off'

/** What the Python engine returns, cached so redraws never wait on Python. */
export type TreeView = {
  season: string
  percent: number
  left: number
  source: 'five_hour' | 'context'
  label: string
  resetText: string
  tip: string
  svgBand: string
  svgPane: string
  textArt: { text: string; color: string | null }[][]
  textLine: string
  statusLine: string
  bandText: string
  hoverText: string
  color: string
  chipColor: string
  chipColorLit: string
  moment: Moment | null
  alt: string
}

declare module 'claude-code' {
  interface PluginState {
    'token-tree': {
      view: Shaped<TreeView | null>
      error: string | null
      style: Style
      moment: Shaped<Moment | null>
      demo: boolean
    }
  }
}
