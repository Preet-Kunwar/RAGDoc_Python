/**
 * conversationApi.ts
 *
 * Real backend API client for Conversation and ChatMessage endpoints.
 * Replaces the previous localStorage-based stub implementation.
 *
 * All requests are authenticated via the JWT token that axios attaches automatically
 * through the request interceptor defined in api.ts.
 */
import api from './api';
import type { ApiResponse, Conversation, ChatMessageDto, ConversationMessage } from '../types';

export const conversationApi = {

  /**
   * Fetch all conversations for the currently logged-in user.
   * Corresponds to: GET /api/v1/conversations
   *
   * @returns array of Conversation objects ordered by updatedAt descending
   */
  list: async (): Promise<Conversation[]> => {
    const { data } = await api.get<ApiResponse<Conversation[]>>('/conversations');
    return data.data ?? [];
  },

  /**
   * Fetch all persisted chat messages for a specific conversation.
   * Corresponds to: GET /api/v1/conversations/{conversationId}/messages
   *
   * The backend returns messages ordered by createdAt ascending (oldest first),
   * which is exactly the order the chat view expects.
   *
   * @param conversationId - the UUID of the conversation
   * @returns array of ChatMessageDto objects ordered by createdAt ascending
   */
  getMessages: async (conversationId: string): Promise<ConversationMessage[]> => {
    const { data } = await api.get<ApiResponse<ChatMessageDto[]>>(
      `/conversations/${conversationId}/messages`
    );

    // Map backend ChatMessageDto to UI ConversationMessage.
    // Backend id is a Long (number); UI expects a string id.
    return (data.data ?? []).map((msg) => ({
      id: String(msg.id),
      messageType: msg.messageType,
      content: msg.content,
      createdAt: msg.createdAt,
    } satisfies ConversationMessage));
  },

  /**
   * Delete a conversation and all its messages on the backend.
   * Corresponds to: DELETE /api/v1/conversations/{conversationId}
   *
   * @param conversationId - the UUID of the conversation to delete
   */
  remove: async (conversationId: string): Promise<void> => {
    await api.delete<ApiResponse<void>>(`/conversations/${conversationId}`);
  },

  /**
   * Clears cached state on logout.
   * Since we no longer use localStorage for conversation data, this is a no-op.
   * Kept for API compatibility with authStore.ts so no other file needs to change.
   */
  clearUserData: (_userId: string): void => {
    // No localStorage data to clear — conversations are now persisted on the backend.
    // The authStore still calls this on logout; it is intentionally a no-op here.
  },
};
