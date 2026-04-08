/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#0a0a0f',
        surface: '#13131a',
        border: '#1e1e2e',
        low: '#22c55e',
        medium: '#f59e0b',
        high: '#f97316',
        critical: '#ef4444',
        text: '#e2e8f0',
        muted: '#64748b',
        accent: '#6366f1',
      }
    },
  },
  plugins: [],
}
