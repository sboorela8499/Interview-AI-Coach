// Design tokens taken from the Stitch screens.
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.js"],
  theme: {
    extend: {
      colors: {
        primary: { DEFAULT: "#D9481B", hover: "#C23D14", soft: "#2C160E", ink: "#FF9E7D" },
        violet: { DEFAULT: "#8B5CF6", soft: "#1E1633", ink: "#C4B5FD" },
        success: { DEFAULT: "#22C55E", soft: "#11281B", ink: "#4ADE80" },
        warning: { DEFAULT: "#FACC15", soft: "#29210B", ink: "#FDE047" },
        danger: { DEFAULT: "#EF4444", soft: "#2B1215", ink: "#FCA5A5", line: "#7F1D1D" },
        page: "#0B0B0D",
        card: "#141416",
        well: "#19191C",
        raised: "#202024",
        track: "#2A2A30",
        fg: "#F4F4F6",
        muted: "#9A9AA6",
        line: "#26262B",
        onprimary: "#0D0D0D",
      },
      borderRadius: { DEFAULT: "10px", md: "12px", lg: "16px", xl: "20px" },
      fontFamily: {
        title: ['"Plus Jakarta Sans"', "sans-serif"],
        body: ["Inter", "sans-serif"],
        mono: ['"JetBrains Mono"', "monospace"],
      },
    },
  },
  plugins: [],
};
