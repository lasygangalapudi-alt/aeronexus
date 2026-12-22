/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#040914',
          900: '#071124',
          850: '#0B1730',
          800: '#0F1F3D',
          700: '#162C54',
          600: '#1E3A6E',
        },
        cyanx: {
          300: '#67E8F9',
          400: '#22D3EE',
          500: '#06B6D4',
          600: '#0891B2',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 24px rgba(34, 211, 238, 0.16)',
        'glow-strong': '0 0 36px rgba(6, 182, 212, 0.30)',
      },
    },
  },
  plugins: [],
};
