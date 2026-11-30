/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#071021",
          900: "#0B1933",
          800: "#112447",
          700: "#1B3668",
          600: "#274C8F",
        },
        saffron: {
          500: "#E67E22",
          600: "#D35400",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        display: ["Plus Jakarta Sans", "Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      boxShadow: {
        card: "0 1px 3px 0 rgba(11, 25, 51, 0.06), 0 1px 2px -1px rgba(11, 25, 51, 0.04)",
        elevated: "0 10px 30px -10px rgba(11, 25, 51, 0.14)",
      },
    },
  },
  plugins: [],
};
