interface Props {
  onToggleFiles: () => void
}

export function TopNav({ onToggleFiles }: Props) {
  return (
    <header className="flex shrink-0 items-center justify-between border-b border-edge px-4 py-3 md:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onToggleFiles}
          className="grid h-8 w-8 place-items-center rounded-full border border-edge text-lede md:hidden"
          aria-label="Documenti indicizzati"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M4 7h16M4 12h16M4 17h10" strokeLinecap="round" />
          </svg>
        </button>
        <span className="flex items-center gap-2 font-display text-base font-semibold tracking-tight text-white md:text-lg">
          <span className="h-2 w-2 rounded-full bg-lime" />
          Gestionale Anitia
        </span>
        <span className="hidden text-sm text-muted sm:inline">· assistente RAG</span>
      </div>
    </header>
  )
}
