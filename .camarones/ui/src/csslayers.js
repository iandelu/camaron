// The class names of a stylesheet per cascade layer, for the tests that read a built sheet: a Map from the layer's
// name (dotted when nested, '' outside any layer) to its classes, the layers in the order the sheet first names them.

// Their bodies hold frames or descriptors, not rules.
const OPAQUE = /^@(?:-webkit-)?(?:keyframes|font-face|property|counter-style|page|font-feature-values|position-try)\b/
const ESC = String.raw`\\[0-9a-fA-F]{1,6}\s?|\\[^\n\r\f0-9a-fA-F]`
const CLASS = new RegExp(String.raw`\.(-{0,2}(?:[_a-zA-Z\u00a0-\uffff]|${ESC})(?:[\w\u00a0-\uffff-]|${ESC})*)`, 'g')

const unescape = (name) => name.replace(/\\([0-9a-fA-F]{1,6})\s?|\\(.)/g,
  (_, hex, char) => (hex ? String.fromCodePoint(parseInt(hex, 16)) : char))

export function classesByLayer(css) {
  const layers = new Map()
  const layer = (name) => layers.get(name) ?? layers.set(name, new Set()).get(name)
  const within = (parent, name) => (parent ? `${parent}.${name}` : name)
  const open = []
  const here = () => open.at(-1) ?? { name: '', opaque: false }
  let prelude = ''
  for (let i = 0; i < css.length; i++) {
    const c = css[i]
    if (c === '/' && css[i + 1] === '*') {
      const end = css.indexOf('*/', i + 2)
      i = end === -1 ? css.length : end + 1
    } else if (c === '"' || c === "'") {
      let j = i + 1
      while (j < css.length && css[j] !== c) j += css[j] === '\\' ? 2 : 1
      i = j
      prelude += ' '
    } else if (c === '\\') {
      prelude += c + (css[i + 1] ?? '')
      i++
    } else if (c === '{') {
      const head = prelude.trim()
      const { name, opaque } = here()
      prelude = ''
      const named = head.match(/^@layer(?:\s+([\w.-]+))?\s*$/)
      if (opaque || OPAQUE.test(head)) open.push({ name, opaque: true })
      else if (named) {
        const inner = within(name, named[1] ?? '(anonymous)')
        layer(inner)
        open.push({ name: inner, opaque: false })
      } else {
        if (!head.startsWith('@')) for (const [, cls] of head.matchAll(CLASS)) layer(name).add(unescape(cls))
        open.push({ name, opaque: false })
      }
    } else if (c === '}') {
      open.pop()
      prelude = ''
    } else if (c === ';') {
      const statement = prelude.trim().match(/^@layer\s+([\w.\s,-]+)$/)
      if (statement && !here().opaque) for (const n of statement[1].split(',')) layer(within(here().name, n.trim()))
      prelude = ''
    } else prelude += c
  }
  return layers
}
