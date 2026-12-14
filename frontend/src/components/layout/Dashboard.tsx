import { Dropzone } from '../upload/Dropzone'

interface DashboardProps {
  maxBytes: number
  uploadError: string | null
  hasImage: boolean
  imageName: string | null
  onBrowse: () => void
  onFile: (file: File) => void
  onContinue: () => void
}

export function Dashboard({
  maxBytes,
  uploadError,
  hasImage,
  imageName,
  onBrowse,
  onFile,
  onContinue,
}: DashboardProps) {
  return (
    <div className="dashboard">
      <section className="section">
        <div className="section__heading">
          <h2>Welcome to Pixy</h2>
          <p>
            Your Multimedia Systems and Programming workspace.
            Explore the practical sections and their image processing techniques.
          </p>
        </div>

        {hasImage ? (
          <div className="continue-card">
            <div>
              <strong>{imageName}</strong>
              <p>You already have an image uploaded. Continue working on it in Section 3.</p>
            </div>

            <button type="button" className="button button--primary" onClick={onContinue}>
              Go to Section 3
            </button>
          </div>
        ) : null}

        <Dropzone
          maxBytes={maxBytes}
          error={uploadError}
          onBrowse={onBrowse}
          onFile={onFile}
        />
      </section>

      <section className="section">
        <div className="section__heading">
          <h2>Project Sections</h2>
          <p>
            Pixy contains seven practical sections. Each section has its own workspace.
          </p>
        </div>

        <div className="tool-cards">
          {['Section 3', 'Section 4', 'Section 5', 'Section 6', 'Section 7'].map((section) => (
            <div key={section} className="tool-card">
              <span className="tool-card__glyph" aria-hidden="true">
                ✿
              </span>
              <h3>{section}</h3>
              <p>{section === 'Section 3' ? 'Image Reading and Processing' : 'Workspace coming soon'}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}