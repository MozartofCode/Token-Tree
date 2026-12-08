/** What the Python engine returns, cached so redraws never wait on Python. */
export type TreeView = {
  season: string
  percent: number
  source: 'five_hour' | 'context'
  label: string
  resetText: string
  tip: string
  svgBand: string
  svgPane: string
  textArt: { text: string; color: string | null }[][]
  textLine: string
  alt: string
}

declare module 'claude-code' {
  interface PluginState {
    'token-tree': {
      view: Shaped<TreeView | null>
      error: string | null
      bandHidden: boolean
    }
  }
}
