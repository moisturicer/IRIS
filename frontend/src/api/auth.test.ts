/**
 * The auth endpoints: method, path, payload and what a refusal looks like
 * (IR-916). `client.test.ts` covers the refresh interceptor; this covers the
 * calls a screen makes.
 */
import axios from "axios";
import { describe, expect, it, vi } from "vitest";

import { authApi } from "./auth";

vi.mock("@/lib/authSession", () => ({ redirectToLoginSessionExpired: vi.fn() }));
import { installApiStub } from "@/test/apiAdapter";

const stub = installApiStub();

describe("authApi", () => {
  it("reads the public registration email policy", async () => {
    stub.reply({ data: { email_domains: ["cit.edu", "cit-u.edu.ph"] } });

    const res = await authApi.registrationPolicy();

    expect(stub.only()).toMatchObject({ method: "get", url: "/auth/registration-policy/" });
    expect(res.data.email_domains).toEqual(["cit.edu", "cit-u.edu.ph"]);
  });

  it("login posts the credentials to /auth/login/ and returns the response body", async () => {
    stub.reply({ data: { access: "a", remembered: false, user: { id: 1 } } });

    const res = await authApi.login({ email: "a@cit.edu", password: "pw" });

    expect(stub.only()).toMatchObject({
      method: "post", url: "/auth/login/", body: { email: "a@cit.edu", password: "pw" },
    });
    expect(res.data).toMatchObject({ access: "a", remembered: false });
  });

  it("register posts the form to /auth/register/", async () => {
    const payload = {
      email: "a@cit.edu", first_name: "A", last_name: "B", password: "pw", confirm_password: "pw",
      agree_dpa: true as const, ai_consent: false, notice_version: 1,
    };

    await authApi.register(payload);

    expect(stub.only()).toMatchObject({ method: "post", url: "/auth/register/", body: payload });
  });

  it("resendVerification posts only the address to the verification endpoint (IR-643)", async () => {
    await authApi.resendVerification("a@cit.edu");

    expect(stub.only()).toMatchObject({
      method: "post", url: "/auth/verification/resend/", body: { email: "a@cit.edu" },
    });
  });

  it("confirmVerification posts the link's token in a body, never in the URL (ADR-045 §3)", async () => {
    await authApi.confirmVerification("abc-123");

    expect(stub.only()).toMatchObject({
      method: "post", url: "/auth/verification/confirm/", body: { token: "abc-123" },
    });
  });

  it("logout sends no token, only the first-party header: the server reads its cookie (ADR-072)", async () => {
    await authApi.logout();

    const call = stub.only();
    expect(call).toMatchObject({ method: "post", url: "/auth/logout/", body: {} });
    expect(call.headers["X-IRIS-Auth"]).toBe("1");
  });

  it("refreshToken sends no token, only the first-party header, and bypasses apiClient (ADR-072)", async () => {
    // Bare axios, not apiClient: a 401 here must not reach the 401 handler,
    // which would wait on the refresh gate this call holds (a deadlock).
    const post = vi.spyOn(axios, "post").mockResolvedValue({ data: { access: "a", remembered: true } });

    expect(await authApi.refreshToken()).toEqual({ access: "a", remembered: true });

    expect(stub.calls).toHaveLength(0);
    expect(post.mock.calls[0][0]).toMatch(/\/auth\/token\/refresh\/$/);
    expect(post.mock.calls[0][1]).toEqual({});
    expect(post.mock.calls[0][2]).toMatchObject({ headers: { "X-IRIS-Auth": "1" }, withCredentials: true });
    post.mockRestore();
  });

  it("changePassword posts to /auth/password/change/", async () => {
    const payload = { old_password: "a", new_password: "b" };

    await authApi.changePassword(payload);

    expect(stub.only()).toMatchObject({
      method: "post", url: "/auth/password/change/", body: payload,
    });
  });

  it("requestPasswordReset wraps the address as { email }", async () => {
    await authApi.requestPasswordReset("a@cit.edu");

    expect(stub.only()).toMatchObject({
      method: "post", url: "/auth/password/reset/request/", body: { email: "a@cit.edu" },
    });
  });

  it("confirmPasswordReset posts the whole payload to /auth/password/reset/confirm/", async () => {
    const payload = { token: "t", new_password: "pw", confirm_password: "pw" };

    await authApi.confirmPasswordReset(payload);

    expect(stub.only()).toMatchObject({
      method: "post", url: "/auth/password/reset/confirm/", body: payload,
    });
  });

  it("me gets /users/me/", async () => {
    stub.reply({ data: { id: 7, email: "a@cit.edu" } });

    const res = await authApi.me();

    expect(stub.only()).toMatchObject({ method: "get", url: "/users/me/" });
    expect(res.data).toEqual({ id: 7, email: "a@cit.edu" });
  });

  it("updateMe patches only what it was given", async () => {
    await authApi.updateMe({ first_name: "Kay" });

    expect(stub.only()).toMatchObject({
      method: "patch", url: "/users/me/", body: { first_name: "Kay" },
    });
  });

  it("sends no Authorization header when nobody is signed in", async () => {
    await authApi.requestPasswordReset("a@cit.edu");

    expect(stub.only().headers).not.toHaveProperty("Authorization");
  });

  describe("a refusal", () => {
    it("rejects a wrong password, a 401 as the server sends it, with its body intact", async () => {
      // The 401 passes through the refresh interceptor, which with no session to
      // refresh ends it and rejects with the original error. The redirect is
      // stubbed: on the real /login page it is a no-op.
      stub.reply({ status: 401, data: { detail: "Invalid credentials." } });

      await expect(authApi.login({ email: "a@cit.edu", password: "bad" }))
        .rejects.toMatchObject({ response: { status: 401, data: { detail: "Invalid credentials." } } });
    });

    it("keeps the lock reason a locked account is refused with", async () => {
      stub.reply({ status: 403, data: { detail: "Account locked.", code: "account_locked" } });

      await expect(authApi.login({ email: "a@cit.edu", password: "pw" }))
        .rejects.toMatchObject({ response: { status: 403, data: { code: "account_locked" } } });
    });

    it("rejects a verification link that can't be used", async () => {
      stub.reply({ status: 400, data: { code: "invalid_link" } });

      await expect(authApi.confirmVerification("x")).rejects.toMatchObject({ response: { status: 400 } });
    });

    it("rejects a server error with its status", async () => {
      stub.reply({ status: 500 });

      await expect(authApi.me()).rejects.toMatchObject({ response: { status: 500 } });
    });
  });
});
