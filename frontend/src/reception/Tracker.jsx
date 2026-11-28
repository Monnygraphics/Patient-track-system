import { stateOf } from '../api.js'

// Positions on the demo floor plan: x in percent, y in pixels. One per step, in order.
const SPOTS = [[10, 330], [10, 130], [34, 130], [34, 330], [62, 330], [89, 330], [89, 130], [62, 130]]

export default function Tracker({ patient }) {
  const { steps } = patient
  const found = steps.findIndex((s) => s.key === patient.current_step)
  const at = found === -1 ? steps.length - 1 : found
  const here = found === -1 ? 'done' : stateOf(steps[at]).id
  const initials = patient.full_name.split(' ').map((w) => w[0]).slice(0, 2).join('')

  return (
    <div className="map-scroll">
      <div className="map" role="img" aria-label={found === -1 ? 'Visit complete' : `Patient is at ${steps[at].room}`}>
        {SPOTS.slice(1).map(([x, y], i) => {
          const [px, py] = SPOTS[i]
          const upright = px === x
          const walked = found === -1 || i < at
          return <div key={i} className={'road' + (walked ? ' walked' : '')} style={upright
            ? { left: `calc(${x}% - 5px)`, top: Math.min(y, py), width: 10, height: Math.abs(y - py) }
            : { left: `${Math.min(x, px)}%`, top: y - 5, width: `${Math.abs(x - px)}%`, height: 10 }} />
        })}
        {steps.map((s, i) => {
          const [x, y] = SPOTS[i]
          const state = stateOf(s)
          return (
            <div key={s.key}>
              <div className={'node ' + state.id} style={{ left: `${x}%`, top: y }}>{i + 1}</div>
              <div className={'stop ' + state.id} style={{ left: `${x}%`, top: y < 200 ? y - 108 : y + 36 }}>
                <strong>{s.room.replace(' (demo)', '')}</strong>
                <span>{s.label}</span>
                <b>{state.label}</b>
              </div>
            </div>
          )
        })}
        <div className={'marker ' + here} style={{ left: `${SPOTS[at][0]}%`, top: SPOTS[at][1] }}>{initials}</div>
        <span className="map-note">Demo floor plan. Position follows the steps staff record, not GPS.</span>
      </div>
    </div>
  )
}
