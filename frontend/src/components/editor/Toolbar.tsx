interface ToolbarProps {
  canUndo: boolean
  canRedo: boolean
  canReset: boolean
  compare: boolean
  canCompare: boolean
  onUndo: () => void
  onRedo: () => void
  onReset: () => void
  onToggleCompare: () => void
  onOpenImage: () => void
  onClose: () => void
}

export function Toolbar({
  canUndo,
  canRedo,
  canReset,
  compare,
  canCompare,
  onUndo,
  onRedo,
  onReset,
  onToggleCompare,
  onOpenImage,
  onClose,
}: ToolbarProps) {
  return (
    <div className="toolbar" role="toolbar" aria-label="Editor actions">
      <div className="toolbar__group">
        <button type="button" className="button button--soft" onClick={onUndo} disabled={!canUndo} title="Undo (Ctrl+Z)">
          ↶ Undo
        </button>
        <button type="button" className="button button--soft" onClick={onRedo} disabled={!canRedo} title="Redo (Ctrl+Y)">
          ↷ Redo
        </button>
        <button type="button" className="button button--soft" onClick={onReset} disabled={!canReset} title="Go back to the original image">
          ⟲ Reset
        </button>
      </div>
      <div className="toolbar__group">
        <button
          type="button"
          className={`button ${compare ? 'button--primary' : 'button--soft'}`}
          aria-pressed={compare}
          onClick={onToggleCompare}
          disabled={!canCompare}
          title={canCompare ? 'Compare with the original' : 'Make an edit first, then compare'}
        >
          ◐ Compare
        </button>
        <button type="button" className="button button--soft" onClick={onOpenImage}>
          Open another
        </button>
        <button type="button" className="button button--ghost" onClick={onClose} title="Close this image">
          Close
        </button>
      </div>
    </div>
  )
}
