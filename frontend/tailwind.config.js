/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: 'var(--color-primary)',
          hover: 'var(--color-primary-hover)',
          muted: 'var(--color-primary-muted)',
          lightMuted: 'var(--color-primary-lightMuted)'
        },
        custom: {
          darkBg: '#0A0A0A',
          darkCard: '#111111',
          darkBorder: '#1F1F1F',
          darkText: '#FFFFFF',
          lightBg: '#FFFFFF',
          lightCard: '#F8F8F8',
          lightBorder: '#E5E5E5',
          lightText: '#111111'
        }
      },
      fontFamily: {
        serif: ['"Playfair Display"', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      fontSize: {
        'display-hero': 'var(--font-display-hero)',
        'hero-subtitle': 'var(--font-hero-subtitle)',
        'page-title': 'var(--font-page-title)',
        'section-title': 'var(--font-section-title)',
        'card-title': 'var(--font-card-title)',
        'navigation': 'var(--font-navigation)',
        'body-text': 'var(--font-body-text)',
        'helper-text': 'var(--font-helper-text)',
        'small-label': 'var(--font-small-label)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in': 'fadeIn 0.5s ease-out forwards',
        'slide-up': 'slideUp 0.4s ease-out forwards',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { transform: 'translateY(10px)', opacity: '0' },
          '100%': { transform: 'translateY(0)', opacity: '1' },
        }
      }
    },
  },
  plugins: [],
}
