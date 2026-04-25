import { useRef, useEffect, useState, useCallback, type KeyboardEvent } from "react";
import { Send, Loader2, LayoutPanelLeft, ChevronRight, Brain } from "lucide-react";
import { useChatStore, genMsgId } from "../stores/chat";
import { useAuthStore } from "../stores/auth";
import { streamChat } from "../lib/sse";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { CardRenderer } from "./CardRenderer";
import { GlassButton } from "../glass";

export function ChatPanel() {
  const messages = useChatStore((s) => s.messages);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const conversationId = useChatStore((s) => s.conversationId);
  const isLoggedIn = useAuthStore((s) => s.token !== null);

  const [input, setInput] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = useCallback(() => {
    const text = input.trim();
    if (!text || isStreaming) return;

    const userMsg = { id: genMsgId(), role: "user" as const, content: text };
    useChatStore.getState().addMessage(userMsg);
    setInput("");

    const apiMessages = [
      ...useChatStore.getState().messages
        .filter((m) => m.role === "user" || m.role === "assistant")
        .map((m) => ({ role: m.role, content: m.content })),
    ];

    streamChat(apiMessages, conversationId);
  }, [input, isStreaming, conversationId]);

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4 scrollbar-thin">
        {messages.length === 0 && (
          <div className="flex items-center justify-center h-full text-white/30 text-sm select-none">
            <p>在下方输入框提问，开始对话</p>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                msg.role === "user"
                  ? "bg-white/15 text-white"
                  : "bg-white/5 text-white/90"
              }`}
            >
              {msg.role === "assistant" ? (
                <>
                  {msg.reasoning && (
                    <ReasoningPanel
                      text={msg.reasoning}
                      thinking={!!msg.isStreaming && !msg.content}
                    />
                  )}
                  <MarkdownRenderer
                    content={
                      msg.content ||
                      (msg.isStreaming ? (msg.reasoning ? "" : "思考中...") : "")
                    }
                  />
                  {msg.isStreaming && (
                    <span className="inline-block w-2 h-4 bg-white/50 animate-pulse ml-1 align-middle" />
                  )}
                  {msg.cards && msg.cards.length > 0 && (
                    <div className="mt-3 space-y-2">
                      {msg.cards.map((card, i) => (
                        <CardRenderer key={i} card={card} />
                      ))}
                    </div>
                  )}
                  {msg.canvas && <CanvasChip markdown={msg.canvas} />}
                </>
              ) : (
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{msg.content}</p>
              )}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div className="px-4 pb-4 pt-2">
        <div className="relative flex items-end gap-2 bg-white/8 border border-white/15 rounded-2xl px-4 py-3 backdrop-blur-sm">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={isLoggedIn ? "问点什么..." : "登录后开始对话"}
            disabled={isStreaming}
            rows={1}
            className="flex-1 bg-transparent text-white text-sm outline-none resize-none placeholder:text-white/30 max-h-32 overflow-y-auto"
            style={{ minHeight: 24 }}
          />
          <GlassButton
            size="sm"
            shape="pill"
            onClick={handleSend}
            disabled={isStreaming || !input.trim()}
          >
            {isStreaming ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Send size={16} />
            )}
          </GlassButton>
        </div>
      </div>
    </div>
  );
}

// 思考过程折叠面板
function ReasoningPanel({ text, thinking }: { text: string; thinking: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="mb-2 rounded-lg border border-white/10 bg-white/3 text-white/60 text-xs">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-1.5 px-2.5 py-1.5 hover:bg-white/5 rounded-lg transition"
      >
        <ChevronRight
          size={12}
          className={`shrink-0 transition-transform ${open ? "rotate-90" : ""}`}
        />
        <Brain size={12} className="shrink-0 opacity-70" />
        <span className="flex-1 text-left">
          {thinking ? "思考中..." : "思考过程"}
        </span>
        {thinking && <Loader2 size={11} className="animate-spin opacity-60" />}
      </button>
      {open && (
        <div className="px-3 pb-2 pt-1 border-t border-white/8 whitespace-pre-wrap leading-relaxed text-white/55 max-h-64 overflow-y-auto scrollbar-thin">
          {text}
        </div>
      )}
    </div>
  );
}

// 白板更新提示片：点击切换右侧白板显示
function CanvasChip({ markdown }: { markdown: string }) {
  const canvasVisible = useChatStore((s) => s.canvasVisible);
  const toggleCanvasVisible = useChatStore((s) => s.toggleCanvasVisible);
  const setCanvas = useChatStore((s) => s.setCanvas);
  // 取白板首行作为摘要
  const summary = markdown.trim().split("\n")[0].replace(/^#+\s*/, "").slice(0, 40);
  return (
    <button
      onClick={() => {
        setCanvas(markdown);
        if (!canvasVisible) toggleCanvasVisible();
      }}
      className="mt-3 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-white/8 hover:bg-white/12 border border-white/12 text-xs text-white/70 hover:text-white transition"
    >
      <LayoutPanelLeft size={12} />
      <span>白板已更新</span>
      {summary && <span className="text-white/40">· {summary}</span>}
    </button>
  );
}
