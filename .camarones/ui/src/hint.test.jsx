import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test } from 'vitest'
import { Button, Chip, Hint, TrustPill } from './index.js'

const html = (node) => renderToStaticMarkup(node)
const tag = (out, name) => out.match(new RegExp(`<${name}\\b[^>]*>`))[0]

// The scoped reset reaches [data-slot]: on a cu-* part it would wipe the look ui.css gives it.
test('a hint does not hand its trigger\'s data-slot to the kit part it wraps', () => {
  const out = html(<Hint text="Abre la guía"><Button>Ir</Button></Hint>)
  expect(tag(out, 'button')).toContain('class="cu-btn cu-btn--secondary"')
  expect(tag(out, 'button')).not.toContain('data-slot')
})

test('a child with a data-slot of its own keeps it', () => {
  const out = html(<Hint text="x"><button type="button" data-slot="button">y</button></Hint>)
  expect(tag(out, 'button')).toContain('data-slot="button"')
  expect(tag(out, 'button')).not.toContain('tooltip-trigger')
})

// shadcn sets a part's slot inside the part: the scoped reset and its data-[slot=…] selectors need it there.
test('a part that sets its data-slot inside keeps it', () => {
  const Part = (props) => <button type="button" data-slot="button" {...props}>y</button>
  const out = html(<Hint text="x"><Part /></Hint>)
  expect(tag(out, 'button')).toContain('data-slot="button"')
})

test('a hint is in the page for who cannot hover', () => {
  const out = html(<Hint text="Líneas cubiertas por tests"><button type="button">80 %</button></Hint>)
  const id = out.match(/aria-describedby="([^"]+)"/)?.[1]
  expect(id).toBeTruthy()
  expect(out).toContain(`id="${id}"`)
  expect(out.split('Líneas cubiertas por tests').length - 1).toBe(1)
  expect(out).toContain('>80 %</button>')
})

test('a hint keeps the description its child already had', () => {
  const out = html(<Hint text="x"><button type="button" aria-describedby="otro">y</button></Hint>)
  expect(out).toMatch(/aria-describedby="otro [^"]+"/)
})

// The trigger reaches a kit component through the props it does not name: without them the hint could never open.
test.each([
  ['Chip', <Chip>English</Chip>],
  ['TrustPill', <TrustPill trust="confirmed">Confirmada</TrustPill>],
])('a hint describes a %s', (_, child) => {
  const out = html(<Hint text="El idioma de la página">{child}</Hint>)
  const root = tag(out, 'span')
  const id = root.match(/aria-describedby="([^"]+)"/)?.[1]
  expect(id).toBeTruthy()
  expect(out).toContain(`<span id="${id}" class="sr-only">El idioma de la página</span>`)
  expect(root).toContain('data-state="closed"')
  expect(root).not.toContain('data-slot')
})

test.each([
  ['text', 'solo texto'],
  ['a fragment', <><b>a</b></>],
  ['several children', [<b key="a">a</b>, <i key="b">b</i>]],
])('a hint around %s is a programming error that names Hint', (_, child) => {
  expect(() => html(<Hint text="x">{child}</Hint>)).toThrow(/^Hint /)
})

test('a hint without text draws only its child', () => {
  expect(html(<Hint text=""><button type="button">x</button></Hint>)).toBe('<button type="button">x</button>')
})
