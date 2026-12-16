import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import Guide from './Guide'
import { openGuide } from './open'

beforeEach(() => {
  localStorage.clear()
  // jsdom has no modal dialogs.
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
    this.dispatchEvent(new Event('close'))
  }
})
afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

const press = (name: string) =>
  fireEvent.click(screen.getByRole('button', { name }))

test('shows on the first visit, steps to the end and stays closed after', () => {
  render(<Guide />)
  screen.getByRole('dialog', { name: 'Set your targets' })
  for (let i = 0; i < 4; i++) press('Next')
  press('Start')
  expect(screen.queryByRole('dialog')).toBeNull()

  cleanup()
  render(<Guide />)
  expect(screen.queryByRole('dialog')).toBeNull()

  act(() => void openGuide()) // from Settings
  screen.getByRole('dialog', { name: 'Set your targets' })
  press('Skip tutorial')
  expect(screen.queryByRole('dialog')).toBeNull()
})
