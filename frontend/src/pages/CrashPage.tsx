import { ErrorState } from '../components/States'

/** Shown if a page fails to render. */
export function CrashPage() {
  return (
    <main className="mx-auto max-w-lg p-6">
      <ErrorState error={null} retry={() => window.location.reload()} />
    </main>
  )
}
