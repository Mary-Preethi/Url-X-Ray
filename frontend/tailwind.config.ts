import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        obsidian: "#111416",
        "obsidian-elevated": "#181C1F",
        "obsidian-surface": "#1F2428",
        "cool-silver": "#E5E8E7",
        "phosphor-lime": "#C7F05A",
        graphite: "#737C80",
        chalk: "#F4F5F2",
        "threat-red": "#E34C45",
      },
      fontFamily: {
        display: ["var(--font-space-grotesk)", "sans-serif"],
        sans: ["var(--font-inter)", "sans-serif"],
        mono: ["var(--font-ibm-plex-mono)", "monospace"],
      },
      borderRadius: {
        xs: "2px",
        sm: "3px",
        md: "4px",
      },
    },
  },
  plugins: [],
};

export default config;
