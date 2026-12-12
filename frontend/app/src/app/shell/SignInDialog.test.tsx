import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { SignInDialog } from "./SignInDialog";

function renderDialog(onAuthenticated?: (role: string) => void) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <SignInDialog open onAuthenticated={onAuthenticated} />
    </QueryClientProvider>,
  );
}

describe("SignInDialog", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("validates empty password, submits credentials to /api/v1/auth/login, and clears password on success", async () => {
    const user = userEvent.setup();
    const onAuth = vi.fn();

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ role: "owner" }), {
        status: 200,
        headers: { "content-type": "application/json", "x-correlation-id": "cid-auth-1" },
      }),
    );

    renderDialog(onAuth);

    // Empty submit shows inline validation error without calling fetch
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/Enter your password/i);
    expect(fetchSpy).not.toHaveBeenCalled();

    // Valid password submits to /api/v1/auth/login
    const pwInput = screen.getByLabelText("Password");
    await user.type(pwInput, "demo-secret");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(onAuth).toHaveBeenCalledWith("owner"));
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const [url, init] = fetchSpy.mock.calls[0]!;
    expect(url).toBe("/api/v1/auth/login");
    expect(init?.method).toBe("POST");
    expect(init?.credentials).toBe("same-origin");
    expect(pwInput).toHaveValue("");
  });

  it("shows inline error with correlation id on 401 failure", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "invalid_credentials" }), {
        status: 401,
        headers: { "content-type": "application/json", "x-correlation-id": "cid-bad-pw" },
      }),
    );

    renderDialog();
    await user.type(screen.getByLabelText("Password"), "wrong");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => expect(screen.getByText(/invalid_credentials/i)).toBeInTheDocument());
    expect(screen.getByText(/cid-bad-pw/)).toBeInTheDocument();
  });

  it("retries sign-in with the credentials currently typed, not the previous failed payload", async () => {
    const user = userEvent.setup();
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "invalid_credentials" }), {
          status: 401,
          headers: { "content-type": "application/json", "x-correlation-id": "cid-bad-pw" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ role: "owner" }), {
          status: 200,
          headers: { "content-type": "application/json", "x-correlation-id": "cid-auth-2" },
        }),
      );

    renderDialog();
    const pwInput = screen.getByLabelText("Password");
    await user.type(pwInput, "wrong");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    await waitFor(() => expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument());

    await user.clear(pwInput);
    await user.type(pwInput, "corrected-secret");
    await user.click(screen.getByRole("button", { name: "Retry" }));

    await waitFor(() => expect(fetchSpy).toHaveBeenCalledTimes(2));
    const secondBody = JSON.parse(String(fetchSpy.mock.calls[1]![1]?.body));
    expect(secondBody.password).toBe("corrected-secret");
  });
});
