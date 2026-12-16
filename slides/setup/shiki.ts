import { defineShikiSetup } from '@slidev/types'
import trace from './trace.tmLanguage.json'

export default defineShikiSetup(() => ({
  themes: {
    dark: 'ayu-dark',
    light: 'min-light',
  },
  // ```trace blocks: trace.py's output, coloured like it is in the terminal
  langs: [trace as any],
}))
