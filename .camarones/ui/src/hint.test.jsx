import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test } from 'vitest'
import { Button, Hint } from './index.js'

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

test('a hint without text draws only its child', () => {
  expect(html(<Hint text=""><button type="button">x</button></Hint>)).toBe('<button type="button">x</button>')
})
