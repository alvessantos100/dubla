export function Google() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.09-1.92 3.27-4.75 3.27-8.1Z"
        fill="#4285F4"
      />
      <path
        d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.99.66-2.25 1.06-3.71 1.06a6.6 6.6 0 0 1-6.18-4.56H2.13v2.85A11 11 0 0 0 12 23Z"
        fill="#34A853"
      />
      <path
        d="M5.82 14.07a6.7 6.7 0 0 1 0-4.14V7.08H2.13a11.05 11.05 0 0 0 0 9.84z"
        fill="#FBBC05"
      />
      <path
        d="M12 5.37c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.08 14.97 1 12 1A11 11 0 0 0 2.13 7.08l3.69 2.85A6.6 6.6 0 0 1 12 5.37Z"
        fill="#EA4335"
      />
    </svg>
  )
}

export function Flag({ br = false }: { br?: boolean }) {
  return (
    <svg width="22" height="16" viewBox="0 0 22 16" className="flag" aria-hidden="true">
      {br ? (
        <>
          <rect width="22" height="16" fill="#11965b" />
          <path d="M1.5 8 11 1.4 20.5 8 11 14.6Z" fill="#ffdd32" />
          <circle cx="11" cy="8" r="3.9" fill="#1544a3" />
          <path d="M7.2 7q4.2-.5 7.3 2.4" stroke="#fff" strokeWidth=".9" fill="none" />
        </>
      ) : (
        <>
          <rect width="22" height="16" fill="#fff" />
          {Array.from({ length: 7 }, (_, i) => (
            <rect key={i} y={i * 2.46} width="22" height="1.23" fill="#e14a5a" />
          ))}
          <rect width="10" height="8.6" fill="#394890" />
          {Array.from({ length: 16 }, (_, i) => (
            <circle
              key={i}
              cx={1.4 + 2.4 * (i % 4)}
              cy={1.3 + 2 * Math.floor(i / 4)}
              r=".46"
              fill="white"
            />
          ))}
        </>
      )}
    </svg>
  )
}

// A small layered media stack with a waveform peeking out on either side.
export function FileArt() {
  const heights = [
    7, 14, 9, 22, 15, 34, 51, 24, 36, 18, 12, 25, 44, 64, 37, 17, 28, 12, 24, 15, 11, 9,
  ]
  return (
    <svg className="art" viewBox="0 0 400 150" aria-hidden="true">
      <defs>
        <linearGradient id="wave" x1="0" y1="0" x2="1" y2="0">
          <stop stopColor="#f4f1ff" />
          <stop offset=".6" stopColor="#cebefc" />
          <stop offset="1" stopColor="#ac90fc" />
        </linearGradient>
        <linearGradient id="card" x2=".65" y2="1">
          <stop stopColor="#a28aff" />
          <stop offset=".5" stopColor="#815ffc" />
          <stop offset="1" stopColor="#5934e9" />
        </linearGradient>
        <linearGradient id="back" x2=".65" y2="1">
          <stop stopColor="#ebe7ff" />
          <stop offset="1" stopColor="#a597ff" />
        </linearGradient>
        <filter id="shadow" x="-50%" y="-60%" width="200%" height="240%">
          <feDropShadow dx="1" dy="7" stdDeviation="6" floodColor="#4b20c6" floodOpacity=".19" />
        </filter>
        <filter id="soft" x="-40%" y="-50%" width="180%" height="220%">
          <feDropShadow dx="0" dy="3" stdDeviation="3" floodColor="#4929af" floodOpacity=".15" />
        </filter>
        <g id="waves" stroke="url(#wave)" strokeWidth="3.5" strokeLinecap="round">
          <path
            d={heights.map((n, i) => 'M' + (6 + i * 6.8) + ' ' + (80 - n / 2) + 'v' + n).join(' ')}
          />
        </g>
        <path id="glint" d="M0-9Q1-1 8 0Q1 1 0 9Q-1 1-8 0Q-1-1 0-9Z" />
      </defs>
      <use href="#waves" />
      <use href="#waves" transform="translate(400 0) scale(-1 1)" />
      <g filter="url(#soft)" transform="rotate(-14 191 74)">
        <rect
          x="138"
          y="34"
          width="97"
          height="73"
          rx="14"
          fill="url(#back)"
          stroke="#fff"
          strokeWidth="2"
        />
      </g>
      <g transform="rotate(13 210 78)" filter="url(#soft)">
        <rect
          x="162"
          y="34"
          width="99"
          height="74"
          rx="14"
          fill="#d8ccff"
          stroke="white"
          strokeWidth="2"
        />
      </g>
      <g filter="url(#shadow)">
        <rect
          x="148"
          y="48"
          width="104"
          height="75"
          rx="15"
          fill="url(#card)"
          stroke="#fdfcff"
          strokeWidth="2.5"
        />
        <rect
          x="154"
          y="54"
          width="92"
          height="63"
          rx="10"
          fill="none"
          stroke="#fff"
          strokeOpacity=".25"
        />
        <path d="M191 72q0-5 5-2.4l21 12.5q5 3 0 6.2l-21 12.4q-5 2.6-5-2.4Z" fill="white" />
      </g>
      <use href="#glint" x="126" y="28" fill="#ad93ff" />
      <use href="#glint" x="274" y="44" fill="#8e74f4" />
      <use href="#glint" transform="translate(114 113) scale(.69)" fill="#c8b6ff" />
      <circle cx="248" cy="16" r="2.5" fill="#c4aaff" />
      <circle cx="288" cy="107" r="2.5" fill="#d4c8ff" />
    </svg>
  )
}
