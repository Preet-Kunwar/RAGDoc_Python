/**
 * conversationStore.ts
 *
 * Zustand store for managing conversations and their chat messages.
 * Conversation persistence is now fully server-side (Spring Boot + JPA).
 * The store calls the real backend API via conversationApi.ts.
 */
import { create } from 'zustand';
import type { Conversation, ConversationMessage } from '../types';
import { conversationApi } from '../services/conversationApi';
import { useAuthStore } from './authStore';

interface ConversationState {
  conversations: Conversation[];
  activeConversationId: string;
  messages: Record<string, ConversationMessage[]>;
  streamingMode: boolean;
  isLoadingChats: boolean;
  isLoadingMessages: boolean;

  setStreamingMode: (mode: boolean) => void;
  loadChats: () => Promise<void>;
  selectChat: (id: string) => Promise<void>;
  newChat: () => void;
  deleteChat: (id: string) => Promise<void>;
  renameChat: (id: string, newTitle: string) => void;
  appendMessage: (
    conversationId: string,
    message: ConversationMessage,
    customTitle?: string
  ) => void;
  updateLastMessageContent: (conversationId: string, messageId: string, content: string, isStreaming?: boolean) => void;
  updateMessageMetadata: (
    conversationId: string,
    messageId: string,
    updates: Partial<ConversationMessage>
  ) => void;
  getActiveMessages: () => ConversationMessage[];
  reset: () => void;
}

// Helper: read streaming mode preference from localStorage per user
const getPrefKey = (userId: string) => `docmind:${userId}:streamingMode`;

const initialConversationId = crypto.randomUUID();

export const useConversationStore = create<ConversationState>((set, get) => ({
  conversations: [],
  activeConversationId: initialConversationId,
  messages: {},
  streamingMode: true,
  isLoadingChats: false,
  isLoadingMessages: false,

  setStreamingMode: (mode: boolean) => {
    const userId = useAuthStore.getState().user?.id ?? 'anonymous';
    localStorage.setItem(getPrefKey(userId), JSON.stringify(mode));
    set({ streamingMode: mode });
  },

  /**
   * Called once on login / app mount.
   * Fetches all conversations from the backend and pre-loads messages
   * for the first (most-recently updated) conversation.
   */
  loadChats: async () => {
    const userId = useAuthStore.getState().user?.id;
    if (!userId) return;

    set({ isLoadingChats: true });
    try {
      // Restore streaming mode preference from localStorage
      const savedMode = localStorage.getItem(getPrefKey(userId));
      if (savedMode !== null) {
        set({ streamingMode: JSON.parse(savedMode) });
      }

      // Fetch conversations from the backend
      const chats = await conversationApi.list();
      set({ conversations: chats });

      // Auto-select and load the first conversation if none is active yet
      const currentActiveId = get().activeConversationId;
      if (chats.length > 0 && currentActiveId === initialConversationId) {
        const firstChat = chats[0];
        set({ activeConversationId: firstChat.id });

        // Eagerly load messages for the first conversation
        const msgs = await conversationApi.getMessages(firstChat.id);
        set((state) => ({
          messages: { ...state.messages, [firstChat.id]: msgs },
        }));
      }
    } catch (err) {
      console.error('Failed to load chats from backend', err);
    } finally {
      set({ isLoadingChats: false });
    }
  },

  /**
   * Selects a conversation and lazily loads its messages from the backend
   * if they have not already been loaded into the in-memory cache.
   */
  selectChat: async (id: string) => {
    set({ activeConversationId: id });

    // Only fetch from the backend if messages are not already cached
    const existingMsgs = get().messages[id];
    if (!existingMsgs) {
      set({ isLoadingMessages: true });
      try {
        const msgs = await conversationApi.getMessages(id);
        set((state) => ({
          messages: { ...state.messages, [id]: msgs },
        }));
      } catch (err) {
        console.error(`Failed to load messages for conversation ${id}`, err);
      } finally {
        set({ isLoadingMessages: false });
      }
    }
  },

  /**
   * Creates a new blank conversation locally.
   * A backend Conversation record is created automatically by the backend
   * (via RagService.ensureConversationExists) when the first message is sent.
   */
  newChat: () => {
    const newId = crypto.randomUUID();
    set((state) => ({
      activeConversationId: newId,
      messages: { ...state.messages, [newId]: [] },
    }));
  },

  /**
   * Deletes a conversation on the backend, then removes it from local state.
   * If the deleted chat was the active one, the next available chat is selected.
   */
  deleteChat: async (id: string) => {
    try {
      await conversationApi.remove(id);
    } catch (err) {
      console.error(`Failed to delete conversation ${id} on backend`, err);
      // Continue to remove from local state even if the backend call fails,
      // so the UI stays consistent.
    }

    set((state) => {
      const nextConversations = state.conversations.filter((c) => c.id !== id);
      const nextMessages = { ...state.messages };
      delete nextMessages[id];

      let nextActiveId = state.activeConversationId;
      if (state.activeConversationId === id) {
        if (nextConversations.length > 0) {
          nextActiveId = nextConversations[0].id;
        } else {
          nextActiveId = crypto.randomUUID();
          nextMessages[nextActiveId] = [];
        }
      }

      return {
        conversations: nextConversations,
        messages: nextMessages,
        activeConversationId: nextActiveId,
      };
    });
  },

  /**
   * Renames a conversation locally in the UI.
   * Note: a full rename API endpoint is not yet exposed on the backend.
   * The title is managed locally here for UX purposes and the backend
   * title is set on first message send via RagService.ensureConversationExists.
   */
  renameChat: (id: string, newTitle: string) => {
    const trimmed = newTitle.trim();
    if (!trimmed) return;

    set((state) => ({
      conversations: state.conversations.map((c) =>
        c.id === id ? { ...c, title: trimmed, updatedAt: new Date().toISOString() } : c
      ),
    }));
  },

  /**
   * Appends a message to the local in-memory message list for the given conversation
   * and updates the conversation list entry's metadata.
   *
   * The actual persistence to the database is handled by the backend's JpaChatMemory
   * when the /chat/query or /chat/stream endpoint is called.
   */
  appendMessage: (conversationId: string, message: ConversationMessage, customTitle?: string) => {
    const currentMsgs = get().messages[conversationId] || [];
    const updatedMsgs = [...currentMsgs, message];

    const now = new Date().toISOString();
    const existingChat = get().conversations.find((c) => c.id === conversationId);
    let updatedChat: Conversation;

    if (!existingChat) {
      const rawTitle = customTitle || message.content || 'New Chat';
      const title = rawTitle.slice(0, 45) + (rawTitle.length > 45 ? '…' : '');
      updatedChat = {
        id: conversationId,
        title: title.trim() || 'New Chat',
        createdAt: now,
        updatedAt: now,
      };
    } else {
      updatedChat = {
        ...existingChat,
        updatedAt: now,
      };
    }

    set((state) => {
      const otherChats = state.conversations.filter((c) => c.id !== conversationId);
      return {
        conversations: [updatedChat, ...otherChats],
        messages: {
          ...state.messages,
          [conversationId]: updatedMsgs,
        },
      };
    });
  },

  /**
   * Updates the content and streaming state of an existing message in place.
   * Used during SSE streaming to progressively update the assistant bubble.
   */
  updateLastMessageContent: (conversationId: string, messageId: string, content: string, isStreaming = true) => {
    set((state) => {
      const chatMsgs = state.messages[conversationId] || [];
      const updated = chatMsgs.map((m) => (m.id === messageId ? { ...m, content, isStreaming } : m));
      return {
        messages: {
          ...state.messages,
          [conversationId]: updated,
        },
      };
    });
  },

  /**
   * Merges partial updates (citations, responseTimeMs, isStreaming) into an existing message.
   * Used after the stream finishes to attach citations and final metadata.
   */
  updateMessageMetadata: (conversationId: string, messageId: string, updates: Partial<ConversationMessage>) => {
    set((state) => {
      const chatMsgs = state.messages[conversationId] || [];
      const updatedList = chatMsgs.map((m) => (m.id === messageId ? { ...m, ...updates } : m));
      return {
        messages: {
          ...state.messages,
          [conversationId]: updatedList,
        },
      };
    });
  },

  getActiveMessages: () => {
    const activeId = get().activeConversationId;
    return get().messages[activeId] || [];
  },

  reset: () => {
    const newId = crypto.randomUUID();
    set({
      conversations: [],
      activeConversationId: newId,
      messages: { [newId]: [] },
      isLoadingChats: false,
      isLoadingMessages: false,
    });
  },
}));
