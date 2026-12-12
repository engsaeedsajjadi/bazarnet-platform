import type { Config } from "tailwindcss";
const config: Config = { content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"], theme: { extend: { colors: { bazar: { ink: "#172A24", green: "#1E6B4E", lime: "#B7D96B", sand: "#F4F1E8", paper: "#FCFBF7" } } } }, plugins: [] };
export default config;
