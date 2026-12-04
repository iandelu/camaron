import { expect, test } from 'vitest'
import { classesByLayer } from './csslayers.js'

const sheet = String.raw`
/* .commented { } */
@layer theme, legacy, base, components, utilities;
@layer legacy {
  .card, .card > .title:hover { color: red }
  @media (min-width: 40.5rem) { @supports (display: grid) { .wide .cols { display: grid } } }
  .quote::before { content: ".quoted { } \"still a string\"" }
  a[href$='.pdf'] { color: blue }
}
@layer utilities {
  .data-\[side\=top\]\:x[data-side="top"] { --x: 1 }
  .w-0\.5 { width: .125rem }
  .\32 xl\:p-4 { padding: 1rem }
}
@layer legacy { .card { margin: 0 } .late { margin: 0 } }
@keyframes fade { from { opacity: 0 } 50.5% { opacity: .5 } }
@layer base { :where([data-slot]) { margin: 0 } }
.loose { color: green }
`

const names = (set) => [...set].sort()

test('the layers come in the order the sheet first names them, and a rule outside any layer under ""', () => {
  expect([...classesByLayer(sheet).keys()]).toEqual(['theme', 'legacy', 'base', 'components', 'utilities', ''])
})

test('a layer gathers its classes from every one of its blocks, through nested at-rules', () => {
  expect(names(classesByLayer(sheet).get('legacy'))).toEqual(['card', 'cols', 'late', 'quote', 'title', 'wide'])
})

test('an escaped name is read as the class it names', () => {
  expect(names(classesByLayer(sheet).get('utilities'))).toEqual(['2xl:p-4', 'data-[side=top]:x', 'w-0.5'])
})

test('comments, strings, keyframes and attribute values name no class', () => {
  const layers = classesByLayer(sheet)
  const all = [...layers.values()].flatMap((set) => [...set])
  for (const word of ['commented', 'quoted', 'pdf', '5rem']) expect(all).not.toContain(word)
  expect(names(layers.get('base'))).toEqual([])
  expect(names(layers.get(''))).toEqual(['loose'])
})

test('a minified sheet reads the same, nested layers take dotted names', () => {
  const layers = classesByLayer('@layer properties{@supports (x:y){*,:before{--a:0}}}@layer legacy{.a{b:c}@layer x{.d .e{f:g}}}')
  expect([...layers.keys()]).toEqual(['properties', 'legacy', 'legacy.x'])
  expect(names(layers.get('legacy'))).toEqual(['a'])
  expect(names(layers.get('legacy.x'))).toEqual(['d', 'e'])
})
