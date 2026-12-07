import React from "react";

interface HealthGaugeProps {
  score: number;
  size?: number;
}

export const HealthGauge: React.FC<HealthGaugeProps> = ({ score, size = 148 }) => {
  const clamped = Math.max(0, Math.min(100, score));
  const strokeWidth = 11;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  const color =
    clamped >= 80 ? "#10B981" : clamped >= 55 ? "#F59E0B" : "#EF4444";
  const glow =
    clamped >= 80
      ? "drop-shadow(0 0 12px rgba(16,185,129,0.45))"
      : clamped >= 55
      ? "drop-shadow(0 0 12px rgba(245,158,11,0.45))"
      : "drop-shadow(0 0 12px rgba(239,68,68,0.5))";
  const label = clamped >= 80 ? "OPTIMAL" : clamped >= 55 ? "DEGRADED" : "CRITICAL";

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="rgba(148, 163, 184, 0.14)"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          style={{ transition: "stroke-dashoffset 0.55s ease, stroke 0.3s ease", filter: glow }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="mono-num text-3xl font-bold tracking-tight text-white">{Math.round(clamped)}</span>
        <span className="text-[10px] font-semibold tracking-widest uppercase" style={{ color }}>
          {label}
        </span>
      </div>
    </div>
  );
};
