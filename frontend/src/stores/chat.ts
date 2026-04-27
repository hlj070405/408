import { create } from "zustand";

export type AgentCard =
  | {
      type: "question";
      question_id: number;
      is_real_exam: boolean;
      subject?: string | null;
      year?: number | null;
      images?: string[];
    }
  | {
      type: "quiz";
      question_id: number;
      is_real_exam: false;
      stem: string;
      options: Record<string, string>;
      answer: string;
      explain: string;
      subject?: string | null;
    }
  | {
      type: "compare";
      title: string;
      columns: string[];
      rows: string[][];
    };

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  reasoning?: string;
  canvas?: string | null;
  toolCalls?: { tool_name: string; tool_args: Record<string, unknown>; result?: string }[];
  cards?: AgentCard[];
  isStreaming?: boolean;
}

export interface ConversationBrief {
  id: number;
  title: string | null;
  created_at: string;
  updated_at: string;
}

interface ChatState {
  messages: ChatMessage[];
  conversationId: number | null;
  canvas: string | null;
  canvasVisible: boolean;
  isStreaming: boolean;
  conversations: ConversationBrief[];
  pointsBalance: number;

  addMessage: (msg: ChatMessage) => void;
  updateLastAssistant: (partial: Partial<ChatMessage>) => void;
  appendToLastAssistant: (text: string) => void;
  appendReasoningToLastAssistant: (text: string) => void;
  addCardToLastAssistant: (card: AgentCard) => void;
  setCanvas: (md: string | null) => void;
  setCanvasVisible: (v: boolean) => void;
  toggleCanvasVisible: () => void;
  setStreaming: (v: boolean) => void;
  setConversationId: (id: number | null) => void;
  setConversations: (list: ConversationBrief[]) => void;
  setPointsBalance: (b: number) => void;
  addPoints: (delta: number) => void;
  clearMessages: () => void;
  newChat: () => void;
}

let msgCounter = 0;
export function genMsgId() {
  return `msg_${Date.now()}_${++msgCounter}`;
}

export const useChatStore = create<ChatState>()((set) => ({
  messages: [],
  conversationId: null,
  canvas: null,
  canvasVisible: true,
  isStreaming: false,
  conversations: [],
  pointsBalance: 0,

  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),

  updateLastAssistant: (partial) =>
    set((s) => {
      const msgs = [...s.messages];
      for (let i = msgs.length - 1; i >= 0; i--) {
        if (msgs[i].role === "assistant") {
          msgs[i] = { ...msgs[i], ...partial };
          break;
        }
      }
      return { messages: msgs };
    }),

  appendToLastAssistant: (text) =>
    set((s) => {
      const msgs = [...s.messages];
      for (let i = msgs.length - 1; i >= 0; i--) {
        if (msgs[i].role === "assistant") {
          msgs[i] = { ...msgs[i], content: msgs[i].content + text };
          break;
        }
      }
      return { messages: msgs };
    }),

  appendReasoningToLastAssistant: (text) =>
    set((s) => {
      const msgs = [...s.messages];
      for (let i = msgs.length - 1; i >= 0; i--) {
        if (msgs[i].role === "assistant") {
          msgs[i] = { ...msgs[i], reasoning: (msgs[i].reasoning || "") + text };
          break;
        }
      }
      return { messages: msgs };
    }),

  addCardToLastAssistant: (card) =>
    set((s) => {
      const msgs = [...s.messages];
      for (let i = msgs.length - 1; i >= 0; i--) {
        if (msgs[i].role === "assistant") {
          msgs[i] = { ...msgs[i], cards: [...(msgs[i].cards || []), card] };
          break;
        }
      }
      return { messages: msgs };
    }),

  setCanvas: (md) => set({ canvas: md }),
  setCanvasVisible: (v) => set({ canvasVisible: v }),
  toggleCanvasVisible: () => set((s) => ({ canvasVisible: !s.canvasVisible })),
  setStreaming: (v) => set({ isStreaming: v }),
  setConversationId: (id) => set({ conversationId: id }),
  setConversations: (list) => set({ conversations: list }),
  setPointsBalance: (b) => set({ pointsBalance: b }),
  addPoints: (delta) => set((s) => ({ pointsBalance: s.pointsBalance + delta })),
  clearMessages: () => set({ messages: [], conversationId: null, canvas: null }),
  newChat: () => set({ messages: [], conversationId: null, canvas: null }),
}));
