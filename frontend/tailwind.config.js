/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        serif: ['Newsreader', 'Georgia', 'serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      colors: {
        cream: '#F7F3EA',
        paper: '#FFFDF9',
        line: '#E8DFD0',
        ink: '#2A2621',
        muted: '#7C7265',
        accent: '#0F766E',
        accentSoft: '#DDF0EC',
        warm: '#B45309',
        confirmed: '#047857',
        unclear: '#B45309',
        missing: '#BE123C',
      },
      boxShadow: {
        paper: '0 24px 70px -34px rgba(70, 55, 35, 0.5)',
        soft: '0 10px 30px -20px rgba(70, 55, 35, 0.45)',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        rise: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: '0.5' },
          '50%': { opacity: '1' },
        },
      },
      animation: {
        float: 'float 10s ease-in-out infinite',
        rise: 'rise 0.4s ease-out both',
        pulseSoft: 'pulseSoft 2.5s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}
