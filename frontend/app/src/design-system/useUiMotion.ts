import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { motionDefaults, resolveMotionTokens, type MotionTokens } from "./motion";

export function useUiMotion(): MotionTokens {
  const [tokens, setTokens] = useState<MotionTokens>(motionDefaults);

  useEffect(() => {
    const controller = new AbortController();
    void apiFetch<{ ui?: Record<string, unknown> }>("/config", { signal: controller.signal })
      .then((cfg) => {
        if (!controller.signal.aborted) setTokens(resolveMotionTokens(cfg.ui));
      })
      .catch(() => {
        if (!controller.signal.aborted) setTokens(motionDefaults);
      });
    return () => controller.abort();
  }, []);

  return tokens;
}
