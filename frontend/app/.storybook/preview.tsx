import type { Preview } from "@storybook/react-vite";
import { useEffect } from "react";
import "../src/index.css";
import { ToastProvider } from "../src/design-system/primitives/ToastProvider";
import { TooltipProvider } from "../src/design-system/primitives/Tooltip";
import { ThemeProvider, useTheme } from "../src/design-system/ThemeProvider";

function ThemeSync({ mode }: { mode: "dark" | "light" }) {
  const { setTheme } = useTheme();
  useEffect(() => {
    setTheme(mode);
  }, [mode, setTheme]);
  return null;
}

const preview: Preview = {
  globalTypes: {
    theme: {
      description: "Global color theme",
      toolbar: {
        title: "Theme",
        icon: "mirror",
        items: [
          { value: "dark", title: "Dark" },
          { value: "light", title: "Light" },
        ],
        dynamicTitle: true,
      },
    },
  },
  initialGlobals: {
    theme: "dark",
  },
  decorators: [
    (Story, context) => {
      const mode = context.globals.theme === "light" ? "light" : "dark";
      return (
        <ThemeProvider>
          <ThemeSync mode={mode} />
          <TooltipProvider>
            <ToastProvider>
              <div className="min-h-screen bg-bg p-6 text-text">
                <Story />
              </div>
            </ToastProvider>
          </TooltipProvider>
        </ThemeProvider>
      );
    },
  ],
};

export default preview;
