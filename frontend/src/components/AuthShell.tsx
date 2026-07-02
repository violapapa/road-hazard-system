import type { ReactNode } from 'react'

const features = [
  ['◎', 'Smart detection', 'AI-assisted road analysis'],
  ['△', 'Priority alerts', 'Severity-led decisions'],
  ['◇', 'Safer journeys', 'Evidence for every action'],
  ['▥', 'Data insights', 'Clear operational reporting'],
] as const

const detections = [
  ['wet', '◒', 'WET SURFACE', 'Confidence: 92%'],
  ['debris', '△', 'DEBRIS', 'Confidence: 88%'],
  ['pothole', '!', 'POTHOLE', 'Confidence: 89%'],
  ['crack', '!', 'ROAD CRACK', 'Confidence: 91%'],
] as const

export function AuthShell({ children }: { children: ReactNode }) {
  return (
    <main className="auth-page">
      <div className="auth-scene" aria-hidden="true">
        <div className="auth-backdrop" />
        <div className="detection-layer">
          <svg
            className="detection-guides"
            viewBox="0 0 1000 562.5"
            preserveAspectRatio="none"
          >
            <polyline className="guide-wet" points="133,190 225,190 330,292" />
            <polyline
              className="guide-debris"
              points="877,230 760,230 670,371"
            />
            <polyline
              className="guide-pothole"
              points="113,370 150,370 180,478"
            />
            <polyline
              className="guide-crack"
              points="887,370 820,370 770,467"
            />
          </svg>
          {detections.map(([kind, icon, title, confidence]) => (
            <div className={`detection detection-${kind}`} key={kind}>
              <div className="detection-card">
                <span>{icon}</span>
                <div>
                  <strong>{title}</strong>
                  <small>{confidence}</small>
                </div>
              </div>
              <i />
              <b />
            </div>
          ))}
        </div>
      </div>
      <header className="auth-brand">
        <span className="auth-brand-mark">RH</span>
        <div>
          <strong>
            ROAD <em>HAZARD</em>
          </strong>
          <span>DETECTION</span>
          <small>Smart detection. Safer roads.</small>
        </div>
      </header>
      <section className="auth-panel">{children}</section>
      <footer className="auth-features" aria-label="Platform capabilities">
        {features.map(([icon, title, description]) => (
          <div className="auth-feature" key={title}>
            <span>{icon}</span>
            <div>
              <strong>{title}</strong>
              <small>{description}</small>
            </div>
          </div>
        ))}
      </footer>
    </main>
  )
}
