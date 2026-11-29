import { AlertTriangle, ChevronRight, CircleCheck, Clock, FileClock, MessageSquare } from 'lucide-react'

export const GROUPS = {
  delayed: ['Delayed', 'late', AlertTriangle],
  missing: ['Update missing', 'missing', FileClock],
  summary: ['Needs summary', 'now', Clock],
  on_time: ['On time', 'done', CircleCheck],
  complete: ['Completed', 'skip', CircleCheck],
}

// Where in the hospital each step happens.
export const DEPARTMENTS = [
  ['Reception', ['registered']],
  ['Consultation', ['with_doctor', 'test_ordered']],
  ['Sample room', ['sample_taken']],
  ['Laboratory', ['in_lab', 'result_ready']],
  ['Doctor review', ['doctor_review']],
  ['Front desk', ['summary_approved']],
]

export const department = (step) => DEPARTMENTS.find(([, steps]) => steps.includes(step))?.[0] || 'Discharged'

// Initials and file numbers only: patients may see this screen.
export default function VisitTable({ rows, pick }) {
  return (
    <div className="table">
      <div className="thead" aria-hidden="true"><span>Patient</span><span>Current step</span><span>Department</span><span>Time</span><span>Status</span></div>
      {rows.map((r) => {
        const [label, tone] = GROUPS[r.group]
        const finished = r.group === 'complete'
        return (
          <button className="tr" key={r.id} onClick={() => pick(r)}>
            <span className="patient">
              <i className={'avatar ' + tone}>{r.initials.replace(/\./g, '').slice(0, 2)}</i>
              <span><strong>{r.file_number}</strong><small>{r.initials}</small></span>
            </span>
            <span className="step">{r.label}{r.asked && <small><MessageSquare size={12} aria-hidden="true" />{r.reply || 'Update asked'}</small>}</span>
            <span className="dept">{department(r.step)}</span>
            <span className="took">{finished || r.actual_minutes === null ? '' : `${r.actual_minutes} / ${r.expected_minutes} min`}</span>
            <span className="status"><span className={'pill ' + tone}>{label}</span><ChevronRight size={18} aria-hidden="true" /></span>
          </button>
        )
      })}
    </div>
  )
}
