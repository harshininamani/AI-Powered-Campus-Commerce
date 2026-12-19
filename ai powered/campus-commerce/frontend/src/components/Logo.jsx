export default function Logo({ light = false, size = 38 }) {
  const bagFill = light ? "#FFFFFF" : "#0B2545";
  const capFill = "#F5B700";
  const tasselStroke = light ? "#0B2545" : "#FFFFFF";

  return (
    <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <rect x="6" y="13" width="28" height="22" rx="5" fill={bagFill} />
      <path
        d="M14 13V10C14 6.686 16.686 4 20 4C23.314 4 26 6.686 26 10V13"
        stroke={bagFill}
        strokeWidth="2.8"
        strokeLinecap="round"
      />
      <path d="M20 17L29 21.5L20 26L11 21.5L20 17Z" fill={capFill} />
      <path
        d="M14.5 23.8V28C14.5 29.6 17 31 20 31C23 31 25.5 29.6 25.5 28V23.8"
        stroke={tasselStroke}
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}
