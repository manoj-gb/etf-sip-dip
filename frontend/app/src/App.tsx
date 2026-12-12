import { ThemeProvider } from "./design-system/ThemeProvider";
import { TokenPreview } from "./design-system/TokenPreview";

export function App() {
  return (
    <ThemeProvider>
      <TokenPreview />
    </ThemeProvider>
  );
}
