import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { BrowserRouter } from "react-router-dom";
import { isRetryableQueryError } from "../api/client";
import { ToastProvider } from "../design-system/primitives/ToastProvider";
import { TooltipProvider } from "../design-system/primitives/Tooltip";
import { MotionProvider } from "../design-system/MotionProvider";
import { ThemeProvider } from "../design-system/ThemeProvider";

export function createAppQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: (failureCount, error) => failureCount < 2 && isRetryableQueryError(error),
        retryDelay: (attempt) => {
          const base = Math.min(1000 * 2 ** attempt, 8000);
          const jitter = Math.floor(Math.random() * 250);
          return base + jitter;
        },
        refetchOnWindowFocus: false,
      },
      mutations: {
        // Mutations never blind-retry; explicit user Retry reuses the same Idempotency-Key.
        retry: 0,
      },
    },
  });
}

export function AppProviders({
  children,
  queryClient: externalClient,
}: {
  children: ReactNode;
  queryClient?: QueryClient;
}) {
  const [internalClient] = useState(createAppQueryClient);
  const client = externalClient ?? internalClient;

  return (
    <QueryClientProvider client={client}>
      <ThemeProvider>
        <MotionProvider>
          <TooltipProvider>
            <ToastProvider>
              <BrowserRouter basename="/app">{children}</BrowserRouter>
            </ToastProvider>
          </TooltipProvider>
        </MotionProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
