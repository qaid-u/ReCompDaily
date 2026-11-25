import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import App from './App'

test('app shell renders', () => {
  render(<App />)
  expect(screen.getByRole('heading', { name: 'ReComp' })).toBeDefined()
})
