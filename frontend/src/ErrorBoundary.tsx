// A crash shows a way back instead of a blank page.
import { Component, type ReactNode } from 'react'

export default class ErrorBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <main role="alert" className="mx-auto max-w-md space-y-3 p-4">
        <h1 className="text-2xl">Something went wrong</h1>
        <p>
          Reload to carry on. Meals already saved are kept. Anything typed and
          not saved is lost.
        </p>
        <button
          type="button"
          className="button button-primary"
          onClick={() => location.reload()}
        >
          Reload
        </button>
      </main>
    )
  }
}
