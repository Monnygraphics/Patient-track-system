import { Check, ClipboardList, FileCheck, FlaskConical, Stethoscope, Syringe, TestTube, UserRound } from 'lucide-react'
import { stateOf, time } from '../api.js'

// Positions on the floor plan: x in percent, y in pixels. One per step, in order.
const SPOTS = [[12, 200], [12, 82], [37, 82], [37, 200], [63, 200], [88, 200], [88, 82], [63, 82]]
const ICONS = [UserRound, Stethoscope, ClipboardList, Syringe, FlaskConical, TestTube, Stethoscope, FileCheck]

export default function Tracker({ patient }) {
  const { steps } = patient
  const found = steps.findIndex((s) => s.key === patient.current_step)
  const at = found === -1 ? steps.length - 1 : found
  const here = found === -1 ? 'done' : stateOf(steps[at]).id
  const initials = patient.full_name.split(' ').map((w) => w[0]).slice(0, 2).join('')
  const finished = steps.filter((s) => s.status === 'done' || s.status === 'not_needed').length

  return (
    <figure className="journey">
      <figcaption>
        <h2>Live visit map</h2>
        <span className="progress" aria-hidden="true">{steps.map((s) => <i key={s.key} className={stateOf(s).id} />)}</span>
        <span className="muted">{finished} of {steps.length} steps finished</span>
      </figcaption>
      <div className="map-scroll">
        <div className="map" role="img" aria-label={found === -1 ? 'Visit complete' : `Visit is at ${steps[at].room}`}>
          <svg className="roads" aria-hidden="true">
            {SPOTS.slice(1).map(([x, y], i) => {
              const [px, py] = SPOTS[i]
              const kind = found === -1 || i < at - 1 ? 'walked' : i === at - 1 ? 'active ' + here : ''
              return <line key={i} className={kind} x1={`${px}%`} y1={py} x2={`${x}%`} y2={y} />
            })}
          </svg>
          {steps.map((s, i) => {
            const [x, y] = SPOTS[i]
            const state = stateOf(s)
            const Icon = state.id === 'done' ? Check : ICONS[i]
            return (
              <div key={s.key}>
                <div className={'node ' + state.id + (i === at && found !== -1 ? ' here' : '')} style={{ left: `${x}%`, top: y }}><Icon size={20} aria-hidden="true" /></div>
                <div className={'stop ' + state.id} style={{ left: `${x}%`, top: y < 140 ? y - 74 : y + 32 }}>
                  <strong>{s.label}</strong>
                  <span>{s.room}</span>
                </div>
              </div>
            )
          })}
          <div className={'marker ' + here} style={{ left: `${SPOTS[at][0]}%`, top: SPOTS[at][1] }}>{initials}</div>
        </div>
      </div>
      {/* Phones get the same journey as a top-to-bottom route. */}
      <ol className="route">
        {steps.map((s, i) => {
          const state = stateOf(s)
          const Icon = state.id === 'done' ? Check : ICONS[i]
          const current = i === at && found !== -1
          return (
            <li key={s.key} className={state.id + (current ? ' here' : '')} aria-current={current ? 'step' : undefined}>
              <span className="dot"><Icon size={18} aria-hidden="true" /></span>
              <span className="what">
                <strong>{s.label}</strong>
                <span>{s.room} · {s.actual_minutes === null ? `Expected ${s.expected_minutes} min` : `${s.actual_minutes} of ${s.expected_minutes} min`}</span>
                {s.by && <span className="who-did">{s.by}{s.finished_at && ` at ${time(s.finished_at)}`}</span>}
              </span>
              <span className={'pill ' + state.id}>{state.label}</span>
            </li>
          )
        })}
      </ol>
      <p className="muted note">Position follows the steps staff record.</p>
    </figure>
  )
}
