function AssistantMark({ className }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      viewBox="0 0 40 40"
    >
      <path
        d="M20 3.5 34.3 11.7v16.6L20 36.5 5.7 28.3V11.7L20 3.5Z"
        stroke="currentColor"
        strokeLinejoin="round"
        strokeWidth="2"
      />
      <path
        d="M15.2 27V13.5h7.1a4.9 4.9 0 0 1 0 9.8h-7.1m7.1 0 5 3.7"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="2.4"
      />
      <circle cx="29.2" cy="12.2" fill="currentColor" r="2" />
    </svg>
  )
}

export default AssistantMark
