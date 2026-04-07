/**
 * UI store — sidebar state, chat panel, active views.
 */
import { create } from 'zustand';

interface UIState {
  sidebarOpen: boolean;
  chatPanelOpen: boolean;
  activeResidentId: string | null;
  toggleSidebar: () => void;
  setSidebarOpen: (open: boolean) => void;
  toggleChatPanel: () => void;
  setChatPanelOpen: (open: boolean) => void;
  setActiveResidentId: (id: string | null) => void;
}

export const useUIStore = create<UIState>()((set) => ({
  sidebarOpen: true,
  chatPanelOpen: false,
  activeResidentId: null,

  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  toggleChatPanel: () => set((s) => ({ chatPanelOpen: !s.chatPanelOpen })),
  setChatPanelOpen: (open) => set({ chatPanelOpen: open }),
  setActiveResidentId: (id) => set({ activeResidentId: id }),
}));
