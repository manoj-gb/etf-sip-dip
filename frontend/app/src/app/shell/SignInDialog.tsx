import { useQueryClient } from "@tanstack/react-query";
import { Lock } from "lucide-react";
import { useState, type FormEvent } from "react";
import { apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import { SHELL_STATUS_QUERY_KEY } from "../../api/useShellStatus";
import { ActionButton } from "../../design-system/primitives/ActionButton";
import { Input } from "../../design-system/primitives/Input";
import { Modal } from "../../design-system/primitives/Modal";

export interface SignInDialogProps {
  open: boolean;
  onAuthenticated?: (role: string) => void;
}

interface LoginPayload {
  password: string;
  totp?: string;
}

interface LoginResponse {
  role: string;
}

/**
 * Single-user session sign-in dialog triggered automatically when the API returns 401.
 * Posts to POST /api/v1/auth/login with credentials: "same-origin" so the backend's
 * HttpOnly, SameSite=Strict insider_session cookie is stored securely by the browser.
 */
export function SignInDialog({ open, onAuthenticated }: SignInDialogProps) {
  const queryClient = useQueryClient();
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [localError, setLocalError] = useState<string | null>(null);

  const loginAction = useAction<LoginPayload, LoginResponse>({
    actionKey: "auth-login",
    invalidateKeys: [SHELL_STATUS_QUERY_KEY],
    fn: (payload) =>
      apiFetch<LoginResponse>("/auth/login", {
        method: "POST",
        body: payload,
      }),
    onSuccess: (res) => {
      setPassword("");
      setTotp("");
      setLocalError(null);
      void queryClient.invalidateQueries();
      onAuthenticated?.(res.role);
    },
  });

  const submit = () => {
    if (!password) {
      setLocalError("Enter your password to sign in.");
      return;
    }
    setLocalError(null);
    void loginAction.execute({
      password,
      totp: totp.trim() ? totp.trim() : undefined,
    });
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    submit();
  };

  return (
    <Modal
      open={open}
      onOpenChange={() => {
        // Non-dismissible while unauthenticated so protected views never render stale/empty silently.
      }}
      title="Sign in to INSIDER"
      description="Your session has expired or requires authentication. Enter your operator password to continue."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="flex items-center gap-2 rounded-control border border-border bg-raised px-3 py-2 text-label text-text-muted">
          <Lock className="h-3.5 w-3.5 shrink-0 text-accent-text" aria-hidden="true" />
          <span>Session cookie is HttpOnly and SameSite=Strict. Paper mode remains default.</span>
        </div>

        <Input
          label="Password"
          type="password"
          autoComplete="current-password"
          autoFocus
          value={password}
          onChange={(e) => {
            setPassword(e.target.value);
            if (localError) setLocalError(null);
          }}
          error={localError ?? undefined}
          placeholder="Enter ADMIN_PASSWORD"
        />

        <Input
          label="2FA Code (optional)"
          type="text"
          inputMode="numeric"
          autoComplete="one-time-code"
          value={totp}
          onChange={(e) => setTotp(e.target.value)}
          placeholder="6-digit TOTP if enabled"
          helperText="Leave blank unless auth.totp_enabled is turned on."
        />

        <div className="flex justify-end pt-1">
          <ActionButton
            label="Sign in"
            pendingLabel="Signing in..."
            variant="primary"
            isPending={loginAction.isPending}
            isSlow={loginAction.isSlow}
            error={loginAction.error}
            onAction={submit}
            onRetry={() => void loginAction.retry()}
          />
        </div>
      </form>
    </Modal>
  );
}
