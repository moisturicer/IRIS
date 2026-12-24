import { create } from "zustand";
import { forgetReferenceLists } from "@/api/referenceLists";
import { useNoticeStore } from "./notice.store";
import { isAcceptanceRequired } from "@/lib/noticeErrors";
import type { User } from "@/types/auth";
import { authApi } from "@/api/auth";
import { clearAuthSession } from "@/lib/authStorage";
import { forgetSessionAccount, rememberSessionAccount } from "@/lib/authSession";
import { __resetRefreshState, refreshOnce, withRefreshLock } from "@/lib/tokenRefresh";
import { clearOldBrowserLibrary } from "@/lib/recordLibrary";
import { REVIEWER_ROLES, STAFF_ROLES, type RoleName } from "@/lib/constants";

/** The server's answer to a refresh with no cookie: signed out, not a session that ended (ADR-072). */
export const NO_SESSION = "no_session";

interface AuthState {
  user:            User | null;
  accessToken:     string | null;
  isAuthenticated: boolean;
  /**
   * "Keep me signed in" (ADR-072): the session lasts 30 days from sign-in and
   * the idle rule doesn't end it, so the browser's idle watch stays off.
   */
  remembered:      boolean;
  /** False until we have asked the server for a session on load (ADR-072). */
  authReady:       boolean;
  /**
   * Bumped by `login`/`logout`/`clearTokens`. `client.ts` checks it after a refresh resolves and discards the
   * result if it moved, so a signed-out session is never revived.
   */
  sessionEpoch: number;
  /**
   * Set when a stored session could not be restored on load (IR-1081), with the server's reason if any, so the
   * guard can tell that from never having signed in. Cleared by the next sign-in.
   */
  sessionLost: { code: string | null } | null;
  /**
   * True after a deliberate sign-out, until the next sign-in (IR-1242), so the guard doesn't save that page
   * for whoever signs in next on this device.
   */
  signedOut: boolean;

  login:      (user: User, access: string, remembered?: boolean) => void;
  /** `deliberate` only through `signOut`; a session that ended on its own keeps the return trip (IR-1242). */
  logout:     (options?: { deliberate?: boolean }) => void;
  /** The person's own sign-out: revoke the session on the server, then end it here. */
  signOut:    () => Promise<void>;
  updateUser: (user: User) => void;
  setTokens:  (access: string, remembered?: boolean) => void;
  clearTokens: () => void;
  hydrateAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()((set, get) => ({
  user:            null,
  accessToken:     null,
  isAuthenticated: false,
  remembered:      false,
  authReady:       false,
  sessionEpoch:    0,
  sessionLost:     null,
  signedOut:       false,

  login: (user, access, remembered = false) => {
    rememberSessionAccount(user.id);
    // The refresh token is in the server's HttpOnly cookie (ADR-072); this only
    // clears keys earlier versions stored.
    clearAuthSession();
    // Wipe an older build's browser library: someone may have closed the tab without signing out.
    clearOldBrowserLibrary();
    // A sign-in is a new session even with no sign-out before it (`/login` has no guard), so anything in flight
    // for the old one must be discarded (IR-746).
    set((s) => ({
      user,
      accessToken: access,
      remembered,
      isAuthenticated: true,
      sessionLost: null,
      signedOut: false,
      sessionEpoch: s.sessionEpoch + 1,
    }));
  },

  logout: (options) => {
    const deliberate = options?.deliberate === true;
    // Stops future callers joining a stale refresh. A request already awaiting it still resolves, which is why
    // sessionEpoch is bumped too.
    __resetRefreshState();
    useNoticeStore.getState().clear();
    clearAuthSession();
    clearOldBrowserLibrary();
    if (deliberate) forgetSessionAccount();
    // Reference lists are kept per session (IR-1249); the next account asks afresh.
    forgetReferenceLists();
    // One update, so the guard never renders "no session" without knowing why.
    set((s) => ({
      user: null,
      accessToken: null,
      remembered: false,
      isAuthenticated: false,
      signedOut: deliberate,
      sessionEpoch: s.sessionEpoch + 1,
    }));
  },

  signOut: async () => {
    // Signed out here whether or not the server could be told: the person
    // asked to leave, and a failed revoke must not keep them signed in.
    await authApi.logout().catch(() => {});
    get().logout({ deliberate: true });
  },

  updateUser: (user) => set({ user }),

  setTokens: (access, remembered) => {
    set((s) => ({
      accessToken: access,
      remembered: remembered ?? s.remembered,
      isAuthenticated: true,
    }));
  },

  clearTokens: () => {
    __resetRefreshState();
    clearAuthSession();
    clearOldBrowserLibrary();
    set((s) => ({
      accessToken: null,
      remembered: false,
      isAuthenticated: false,
      sessionEpoch: s.sessionEpoch + 1,
    }));
  },

  hydrateAuth: async () => {
    // Keys an earlier version kept in this browser's own storage (ADR-072).
    clearAuthSession();
    // Whether the server gave this browser a session before anything failed.
    let restored = false;
    try {
      /**
       * Always asked (ADR-072 decision 2): the cookie is HttpOnly, so only the server knows; none answers
       * `no_session`. Through the gate and the lock (IR-238): StrictMode double-invokes effects and tabs share a
       * cookie the server rotates, so it must never be presented twice.
       */
      const tokens = await refreshOnce(() => withRefreshLock(() => authApi.refreshToken()));

      restored = true;
      set({
        accessToken: tokens.access,
        remembered: tokens.remembered,
        isAuthenticated: true,
      });

      const { data: user } = await authApi.me();
      rememberSessionAccount(user.id);
      set({ user });
    } catch (err) {
      // The data notice is unanswered, so `me` is refused (IR-790): keep the session; the guard shows the notice.
      if (isAcceptanceRequired(err)) {
        useNoticeStore.getState().require();
        return;
      }
      get().logout();
      const response = (err as { response?: { status?: number; data?: { code?: unknown } } })?.response;
      const code = response?.data?.code;
      // Say a session ended only when one did: a refused session, or a restored one whose account failed to load.
      // `no_session` is a visitor, and an unreachable server says nothing either way.
      const refused = response?.status === 401 && code !== NO_SESSION;
      if (!restored && !refused) return;
      // After `logout`, which would otherwise be read as an ordinary sign-out.
      set({ sessionLost: { code: typeof code === "string" ? code : null } });
    } finally {
      set({ authReady: true });
    }
  },
}));

export const useRole    = () => useAuthStore((s) => s.user?.role_name ?? null);
export const useIsReviewer = () => useAuthStore((s) => REVIEWER_ROLES.includes(s.user?.role_name as RoleName));
export const useIsStaff    = () => useAuthStore((s) => STAFF_ROLES.includes(s.user?.role_name as RoleName));
