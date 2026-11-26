import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('opens without sign-in and calls nothing', () => {
  const fetch = vi.fn()
  vi.stubGlobal('fetch', fetch)

  render(<App />)

  expect(screen.getByRole('heading', { name: 'ReComp' })).toBeDefined()
  expect(screen.getByText('Food logging is not built yet.')).toBeDefined()
  expect(screen.queryByRole('textbox')).toBeNull()
  expect(screen.queryByRole('button')).toBeNull()
  expect(fetch).not.toHaveBeenCalled()
})
