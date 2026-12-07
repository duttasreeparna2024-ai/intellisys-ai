/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#070B14",
        panel: "#0F1626",
        card: "#0F172A",
        borderCyber: "rgba(56, 189, 248, 0.16)",
        cyanPulse: "#06B6D4",
        violetAI: "#8B5CF6",
        emeraldSafe: "#10B981",
        amberWarn: "#F59E0B",
        crimsonCrit: "#EF4444",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      boxShadow: {
        glowCyan: "0 0 24px rgba(6, 182, 212, 0.16)",
        glowViolet: "0 0 24px rgba(139, 92, 246, 0.18)",
        glowRed: "0 0 24px rgba(239, 68, 68, 0.22)",
      },
    },
  },
  plugins: [],
};
