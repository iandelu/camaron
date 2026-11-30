import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test } from 'vitest'
import { ICONS, Icon } from './index.js'

const html = (node) => renderToStaticMarkup(node)

test('an icon beside its word is hidden from assistive technology', () => {
  const out = html(<Icon name="next" />)
  expect(out).toMatch(/^<svg /)
  expect(out).toContain('aria-hidden="true"')
  expect(out).toContain('width="16"')
  expect(out).toContain('stroke-width="1.5"')
})

test('an icon alone carries its label', () => {
  const out = html(<Icon name="close" label="Cerrar" />)
  expect(out).toContain('role="img"')
  expect(out).toContain('aria-label="Cerrar"')
  expect(out).not.toContain('aria-hidden')
})

test('an unknown name is a programming error', () => {
  expect(() => html(<Icon name="nope" />)).toThrow(/nope/)
})

test('one icon per concept', () => {
  expect(new Set(Object.values(ICONS)).size).toBe(Object.keys(ICONS).length)
})
