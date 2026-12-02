'use client';

export default function ErrorPage({ reset }: Readonly<{ error: Error; reset: () => void }>) {
  return (
    <div className="p-6">
      <p>Something went wrong.</p>
      <button type="button" className="mt-2 underline" onClick={reset}>
        Try again
      </button>
    </div>
  );
}
