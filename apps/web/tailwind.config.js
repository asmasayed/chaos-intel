/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "hsl(224, 71%, 4%)",
        foreground: "hsl(213, 31%, 91%)",
        card: "hsl(224, 71%, 7%)",
        "card-foreground": "hsl(213, 31%, 91%)",
        primary: {
          DEFAULT: "hsl(210, 100%, 52%)",
          foreground: "hsl(222.2, 47.4%, 11.2%)",
        },
        secondary: {
          DEFAULT: "hsl(222.2, 47.4%, 11.2%)",
          foreground: "hsl(210, 40%, 98%)",
        },
        destructive: {
          DEFAULT: "hsl(0, 84.2%, 60.2%)",
          foreground: "hsl(210, 40%, 98%)",
        },
        muted: {
          DEFAULT: "hsl(223, 47%, 11%)",
          foreground: "hsl(215.4, 16.3%, 56.9%)",
        },
        border: "hsl(216, 34%, 17%)",
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
    },
  },
  plugins: [],
};
