import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test } from 'vitest'
import { Hint } from './index.js'

const html = (node) => renderToStaticMarkup(node)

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
