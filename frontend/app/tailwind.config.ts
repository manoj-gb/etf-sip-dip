import type { Config } from "tailwindcss";
import { designSystemPreset } from "./src/design-system/tailwind.preset";

export default {
  presets: [designSystemPreset],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: { extend: {} },
  plugins: [],
} satisfies Config;
