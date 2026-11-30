/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: {
          900: '#070C18',
          800: '#0B1120',
          700: '#0F172A',
          600: '#1E293B',
          500: '#334155'
        },
        brand: {
          primary: '#0EA5E9',
          accent: '#0D9488',
          teal: '#14B8A6',
          sky: '#38BDF8',
          emerald: '#10B981',
          rose: '#EF4444',
          amber: '#F59E0B'
        }
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
