// Time used against time expected. Full ring means the expected time has passed.
export default function Ring({ value, tone, size = 56, children }) {
  const r = size / 2 - 4
  const length = 2 * Math.PI * r
  const part = Math.max(0, Math.min(1, value || 0))
  return (
    <span className={'ring ' + tone} style={{ width: size, height: size }}>
      <svg width={size} height={size} aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={r} />
        <circle className="used" cx={size / 2} cy={size / 2} r={r} strokeDasharray={length} strokeDashoffset={length * (1 - part)} />
      </svg>
      <span>{children}</span>
    </span>
  )
}
