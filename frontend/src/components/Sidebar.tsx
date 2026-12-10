interface Props {
  open: boolean
  onClose: () => void
  chunkCount: number | null
}

export function Sidebar({ open, onClose, chunkCount }: Props) {
  return (
    <>
      {open && (
        <div className="fixed inset-0 z-30 bg-black/60 md:hidden" onClick={onClose} />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 shrink-0 flex-col border-r border-edge bg-panel p-5 transition-transform duration-200 md:static md:z-auto md:w-64 md:translate-x-0 md:bg-transparent ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center gap-2 text-sm text-lede">
          <span className="h-2 w-2 rounded-full bg-lime" />
          Indice aggiornato
        </div>

        <p className="mt-6 text-xs font-medium tracking-widest text-muted uppercase">
          Collezione
        </p>

        <div className="mt-3 flex items-center gap-2 rounded-lg border border-edge px-3 py-2 text-sm text-lede">
          <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0 text-muted" fill="none" stroke="currentColor" strokeWidth="1.6">
            <path d="M6 2h9l5 5v15H6z" strokeLinejoin="round" />
            <path d="M15 2v5h5" strokeLinejoin="round" />
          </svg>
          <span className="truncate">KNOWLEDGE-BASE-RAG.md</span>
        </div>
        <p className="mt-2 px-1 text-xs text-muted">
          {chunkCount === null ? '…' : chunkCount} chunk indicizzati
        </p>

        <div className="mt-auto pt-10 text-xs text-muted">
          <p>Modello: qwen3.5:4b</p>
          <p>via Ollama, in locale</p>
        </div>
      </aside>
    </>
  )
}
