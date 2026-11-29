import { AlertTriangle, ChevronRight, CircleCheck, Clock, FileClock, MessageSquare, PartyPopper } from 'lucide-react'
import Ring from '../Ring.jsx'

export const GROUPS = {
  delayed: ['Delayed', 'late', AlertTriangle],
  missing: ['Update missing', 'missing', FileClock],
  summary: ['Needs summary', 'now', Clock],
  on_time: ['On time', 'done', CircleCheck],
  complete: ['Completed', 'done', PartyPopper],
}

// Initials and file numbers only: patients may see this screen.
export default function VisitCard({ row: r, pick, index = 0 }) {
  const [label, tone] = GROUPS[r.group]
  const over = r.actual_minutes - r.expected_minutes
  const finished = r.group === 'complete'
  return (
    <li style={{ '--i': Math.min(index, 10) }}>
      <button className={'visit ' + tone} onClick={() => pick(r)}>
        <Ring value={finished ? 1 : r.actual_minutes === null ? 0 : r.actual_minutes / r.expected_minutes} tone={tone}>{r.initials.replace(/\./g, '').slice(0, 2)}</Ring>
        <span className="info">
          <strong>{r.label}</strong>
          <span>{r.file_number}{!finished && r.actual_minutes !== null && ` · ${r.actual_minutes} of ${r.expected_minutes} min`}</span>
          <span className="tags">
            <span className={'pill ' + tone}>{r.group === 'delayed' ? `${over} min late` : label}</span>
            {r.asked && <span className="pill ask"><MessageSquare size={12} aria-hidden="true" />{r.reply || 'Update asked'}</span>}
          </span>
        </span>
        <ChevronRight className="go" size={20} aria-hidden="true" />
      </button>
    </li>
  )
}
