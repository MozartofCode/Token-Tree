import type { Register } from 'claude-code'

// Thin shell: everything the tree knows lives in ../engine (Python).
export const register: Register = on => {
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) {
      return next(e)
    }
    const { Text } = $.ui.resolve(e)

    return <Text dimColor>🌱 Token Tree is growing…</Text>
  })
}
