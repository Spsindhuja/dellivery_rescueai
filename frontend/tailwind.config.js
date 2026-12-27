/** @type {import('tailwindcss').config} */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: "#10B981",  // Green - Dellivery brand
        secondary: "#8B5CF6", // Purple
        danger: "#EF4444",     // Red - RTO/critical
        warning: "#F59E0B",    // Orange - caution
        info: "#3B82F6",       // Blue - info
        success: "#10B981",    // Green - success
      }
    },
  },
  plugins: [],
}