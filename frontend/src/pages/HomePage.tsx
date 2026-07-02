import { useEffect, useState } from 'react'

import { fetchHealth } from '../api/health.api'

type RequestState = 'loading' | 'success' | 'error'

export function HomePage() {
  const [requestState, setRequestState] = useState<RequestState>('loading')

  useEffect(() => {
    const controller = new AbortController()

    fetchHealth(controller.signal)
      .then(() => setRequestState('success'))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') {
          return
        }

        setRequestState('error')
      })

    return () => controller.abort()
  }, [])

  return (
    <main className="grid min-h-screen place-items-center px-6 py-12">
      <section className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-10 text-center shadow-sm">
        <p className="mb-3 text-sm font-semibold uppercase tracking-[0.2em] text-sky-700">
          Road Hazard Detection System
        </p>
        <h1 className="text-4xl font-bold tracking-tight text-slate-950">
          Hello
        </h1>
        <div
          aria-live="polite"
          className="mt-8 flex items-center justify-center gap-3 text-sm font-medium"
        >
          <span
            aria-hidden="true"
            className={`h-2.5 w-2.5 rounded-full ${
              requestState === 'success'
                ? 'bg-emerald-500'
                : requestState === 'error'
                  ? 'bg-red-500'
                  : 'animate-pulse bg-amber-400'
            }`}
          />
          {requestState === 'loading' && (
            <span className="text-slate-600">Checking backend…</span>
          )}
          {requestState === 'success' && (
            <span className="text-emerald-700">Backend status: ok</span>
          )}
          {requestState === 'error' && (
            <span className="text-red-700">Backend is unavailable</span>
          )}
        </div>
      </section>
    </main>
  )
}
