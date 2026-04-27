import { useEffect } from "react";
import { useAuthStore } from "../stores/auth";
import { useChatStore } from "../stores/chat";
import { Zap, User, MessageSquare, Coins } from "lucide-react";
import { fetchPointsMe } from "../lib/api";

export function StatusBar() {
  const token = useAuthStore((s) => s.token);
  const username = useAuthStore((s) => s.username);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const msgCount = useChatStore((s) => s.messages.length);
  const pointsBalance = useChatStore((s) => s.pointsBalance);
  const setPointsBalance = useChatStore((s) => s.setPointsBalance);

  useEffect(() => {
    if (token) {
      fetchPointsMe()
        .then((p) => setPointsBalance(p.balance))
        .catch(() => {});
    }
  }, [token, setPointsBalance]);

  return (
    <div className="flex items-center justify-between px-4 h-7 bg-black/30 border-t border-white/8 text-[11px] text-white/40 select-none shrink-0">
      <div className="flex items-center gap-3">
        <span className="flex items-center gap-1">
          <span className={`w-1.5 h-1.5 rounded-full ${isStreaming ? "bg-yellow-400 animate-pulse" : "bg-emerald-400"}`} />
          {isStreaming ? "thinking..." : "ready"}
        </span>
        <span className="text-white/25">·</span>
        <span>qwen3.6-plus</span>
      </div>

      <div className="flex items-center gap-3">
        {pointsBalance > 0 && (
          <span className="flex items-center gap-1 text-amber-400/80">
            <Coins size={10} />
            {pointsBalance}
          </span>
        )}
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
