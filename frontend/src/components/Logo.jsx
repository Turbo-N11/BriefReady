export default function Logo({ className = '', size = 30 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      className={className}
      role="img"
      aria-label="BriefReady"
    >
      <rect x="1" y="1" width="30" height="30" rx="9" className="fill-accentSoft" />
      <rect x="1" y="1" width="30" height="30" rx="9" fill="none" className="stroke-accent/25" />
      <path
        d="M11 9.5h7.5L22 13v9.5H11z"
        fill="none"
        strokeWidth="1.6"
        strokeLinejoin="round"
        className="stroke-accent"
      />
      <path d="M18.5 9.5V13H22" fill="none" strokeWidth="1.6" strokeLinejoin="round" className="stroke-accent" />
      <path
        d="M14 18.5l1.8 1.8 3.6-3.8"
        fill="none"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="stroke-accent"
      />
    </svg>
  )
}
