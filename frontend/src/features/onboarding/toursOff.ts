import { accountsApi } from "@/api/accounts";
import { useAuthStore } from "@/store/auth.store";

/** One account setting (IR-1349): no tour starts by itself, but Help's links still start one. */
export const TOURS_OFF_LABEL = "Don't show tours again";

export const TOURS_SETTINGS_HREF = "/settings?tab=help";

/** The anchor is the section's id in `helpSections.tsx`. */
export const GUIDED_TOURS_HREF = `${TOURS_SETTINGS_HREF}#guided-tours`;

/** So Help's list can focus that tour's link. */
export interface TourReturnState {
  tourReturned: string;
}

/** The store changes at once and goes back if the server refuses. */
export async function saveToursOff(off: boolean): Promise<boolean> {
  const before = useAuthStore.getState().user;
  if (!before) return false;
  const was = before.tours_off === true;
  useAuthStore.getState().updateUser({ ...before, tours_off: off });
  const sameAccount = () => {
    const now = useAuthStore.getState().user;
    return now && now.id === before.id ? now : null;
  };
  try {
    const { data } = await accountsApi.setToursOff(off);
    const now = sameAccount();
    if (now && typeof data?.tours_off === "boolean") {
      useAuthStore.getState().updateUser({ ...now, tours_off: data.tours_off });
    }
    return true;
  } catch {
    const now = sameAccount();
    if (now) useAuthStore.getState().updateUser({ ...now, tours_off: was });
    return false;
  }
}
