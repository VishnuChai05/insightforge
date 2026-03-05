/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Mosaic Wellness brand colors
        'mm-primary': '#1a365d',    // Man Matters - Deep blue
        'mm-accent': '#4299e1',
        'bw-primary': '#702459',    // Be Bodywise - Purple
        'bw-accent': '#d53f8c',
        'lj-primary': '#744210',    // Little Joys - Orange/Brown
        'lj-accent': '#ed8936',
        'rl-primary': '#22543d',    // Root Labs - Green
        'rl-accent': '#48bb78',
        // Dark mode colors
        'dark-bg': '#0f172a',
        'dark-card': '#1e293b',
        'dark-border': '#334155',
      },
    },
  },
  plugins: [],
};
