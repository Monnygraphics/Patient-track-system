const COLOURS = [
  ['done', 'Done', 'The step is finished.'],
  ['now', 'In progress', 'The step is running and on time.'],
  ['late', 'Delayed', 'The step has passed its expected time.'],
  ['missing', 'Update missing', 'A later step was recorded before an earlier one.'],
  ['wait', 'Waiting', 'Not started yet.'],
  ['skip', 'Not needed', 'The visit does not need this step.'],
]

const GUIDE = [
  ['Reception', ['Search by name or file number.', 'Confirm date of birth and check-in time.', 'Read "Say to the patient".', 'Send a notification if the visit is late.', 'Register new patients.']],
  ['Nurse', ['Open your queue.', 'Confirm identity.', 'Mark the sample as taken.']],
  ['Lab', ['Answer messages with one tap.', 'Mark each lab step done when it happens.']],
  ['Doctor', ['Mark your steps done.', 'Order a test, or choose No test needed.', 'Draft, check and approve the summary.']],
]

export default function Help({ settings }) {
  return (
    <section className="page narrow">
      <h1>Help</h1>
      {GUIDE.map(([role, lines]) => (
        <article className="card" key={role}>
          <h2>{role}</h2>
          <ol className="how">{lines.map((l) => <li key={l}>{l}</li>)}</ol>
        </article>
      ))}
      <article className="card">
        <h2>What the colours mean</h2>
        {COLOURS.map(([tone, label, text]) => <div className="legend" key={tone}><span className={'pill ' + tone}>{label}</span><span>{text}</span></div>)}
      </article>
      <p className="muted">{settings.name} · {settings.address} · {settings.hours}</p>
    </section>
  )
}
