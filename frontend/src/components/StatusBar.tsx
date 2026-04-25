import { useAuthStore } from "../stores/auth";
import { useChatStore } from "../stores/chat";
import { Zap, User, MessageSquare } from "lucide-react";

export function StatusBar() {
  const username = useAuthStore((s) => s.username);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const msgCount = useChatStore((s) => s.messages.length);

  return (
    <div className="flex items-center justify-between px-4 h-7 bg-black/30 border-t border-white/8 text-[11px] text-white/40 select-none shrink-0">
      <div className="flex items-center gap-3">
        <span className="flex items-center gap-1">
          <span className={`w-1.5 h-1.5 rounded-full ${isStreaming ? "bg-yellow-400 animate-pulse" : "bg-emerald-400"}`} />
          {isStreaming ? "thinking..." : "ready"}
        </span>
        <span className="text-white/25">·</span>
        <span>deepseek-v4-pro</span>
      </div>

      <div className="flex items-center gap-3">
        {msgCount > 0 && (
          <span className="flex items-center gap-1">
            <MessageSquare size={10} />
            {msgCount}
          </span>
        )}
        {username ? (
          <span className="flex items-center gap-1">
            <User size={10} />
            {username}
          </span>
        ) : (
          <span className="flex items-center gap-1 text-white/25">
            <Zap size={10} />
            未登录
          </span>
        )}
      </div>
    </div>
  );
}
