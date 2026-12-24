import { create } from "zustand";
import type { Notification } from "@/types/notifications";
import { useAuthStore } from "./auth.store";

interface NotificationsState {
  items:       Notification[];
  unreadCount: number;
  setItems:    (items: Notification[], total?: number) => void;
  markRead:    (id: number)           => void;
  markAllRead: ()                     => void;
}

export const useNotificationsStore = create<NotificationsState>((set) => ({
  items:       [],
  unreadCount: 0,

  // The caller passes only unread items. `total` is the server's count of all
  // unread, which exceeds `items.length` when the list is paged.
  setItems: (items, total) =>
    set({ items, unreadCount: Math.max(total ?? 0, items.length) }),

  markRead: (id) =>
    set((s) => ({
      items:       s.items.filter((n) => n.id !== id),
      unreadCount: Math.max(0, s.unreadCount - 1),
    })),

  // Clears `items` too: it holds only unread rows, so the bell would list them against a zero badge.
  markAllRead: () => set({ items: [], unreadCount: 0 }),
}));

/**
 * This module state outlives sign-out, so without this the next person on the tab sees the previous
 * account's notifications (IR-746).
 */
useAuthStore.subscribe((state, previous) => {
  if (state.sessionEpoch !== previous.sessionEpoch) {
    useNotificationsStore.setState({ items: [], unreadCount: 0 });
  }
});
