import { expect, test } from 'vitest'
import { lastReads } from './lastread.js'

test('the last answer of a read a screen looks at is there until another one lands', () => {
  const last = lastReads()
  expect(last.peek('a')).toBeNull()
  last.keep('a', { n: 1 })
  expect(last.peek('a')).toEqual({ n: 1 })
  last.keep('a', { n: 2 })
  expect(last.peek('a')).toEqual({ n: 2 })
  expect(last.peek('b')).toBeNull()
})

// React draws nothing again for the same object: a screen whose data did not change stays as it is.
test('an equal answer is given back as the object already on screen', () => {
  const last = lastReads()
  last.peek('a')
  const first = last.keep('a', { rows: [1, { x: 2 }] })
  expect(last.keep('a', { rows: [1, { x: 2 }] })).toBe(first)
  expect(last.keep('a', { rows: [1, { x: 3 }] })).not.toBe(first)
})

// A job's poll asks from a new position each time: kept, every one of them would stay for as long as the window.
test('a read no screen looks at is passed on and not kept', () => {
  const last = lastReads()
  expect(last.keep('jobs/7?since=40', { lines: ['x'] })).toEqual({ lines: ['x'] })
  expect(last.peek('jobs/7?since=40')).toBeNull()
})

test('after a write the next screen waits for the new answer instead of showing the old one', () => {
  const last = lastReads()
  last.peek('a')
  last.keep('a', 1)
  last.forget()
  expect(last.peek('a')).toBeNull()
  expect([last.keep('a', 2), last.peek('a')]).toEqual([2, 2])
})
