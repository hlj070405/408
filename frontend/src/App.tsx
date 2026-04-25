import { useState, useEffect } from "react";
import { History, LogIn, LogOut, Plus, PanelRight, PanelRightClose } from "lucide-react";
import { ChatPanel } from "./components/ChatPanel";
import { CanvasPanel } from "./components/CanvasPanel";
import { StatusBar } from "./components/StatusBar";
import { LoginModal } from "./components/LoginModal";
import { HistoryDrawer } from "./components/HistoryDrawer";
import { GlassButton } from "./glass";
import { useAuthStore } from "./stores/auth";
import { useChatStore } from "./stores/chat";

function App() {
  const [loginOpen, setLoginOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const token = useAuthStore((s) => s.token);
  const username = useAuthStore((s) => s.username);
  const logout = useAuthStore((s) => s.logout);
  const newChat = useChatStore((s) => s.newChat);
  const canvasVisible = useChatStore((s) => s.canvasVisible);
  const toggleCanvasVisible = useChatStore((s) => s.toggleCanvasVisible);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.key === "n") {
        e.preventDefault();
        newChat();
      }
      if (e.ctrlKey && e.key === "b") {
        e.preventDefault();
        if (token) setHistoryOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [token, newChat]);

  return (
    <div className="relative w-screen h-screen overflow-hidden font-sans text-white">
      {/* Background wallpaper */}
      <div
        className="absolute inset-0 bg-cover bg-center"
        style={{
          backgroundImage:
            "url('https://images.unsplash.com/photo-1483728642387-6c3bdd6c93e5?w=1920&q=80')",
        }}
      />
      <div className="absolute inset-0 bg-black/40" />

      {/* Main layout */}
      <div className="relative z-10 flex flex-col h-full">
        {/* Top bar */}
        <div className="flex items-center justify-between px-4 h-11 shrink-0">
          <div className="flex items-center gap-2">
            <span className="text-sm font-semibold tracking-wide opacity-80">Star Void</span>
            <span className="text-[10px] text-white/30">408 AI</span>
          </div>
          <div className="flex items-center gap-1">
            <GlassButton size="sm" shape="rounded" onClick={() => toggleCanvasVisible()}>
              {canvasVisible ? <PanelRightClose size={14} /> : <PanelRight size={14} />}
              <span className="text-xs">白板</span>
            </GlassButton>
            {token && (
              <>
                <GlassButton size="sm" shape="rounded" onClick={() => newChat()}>
                  <Plus size={14} />
                  <span className="text-xs">新对话</span>
                </GlassButton>
                <GlassButton size="sm" shape="rounded" onClick={() => setHistoryOpen(true)}>
                  <History size={14} />
                </GlassButton>
              </>
            )}
            {token ? (
              <GlassButton size="sm" shape="rounded" onClick={() => { logout(); useChatStore.getState().newChat(); }}>
                <LogOut size={14} />
                <span className="text-xs">{username}</span>
              </GlassButton>
            ) : (
              <GlassButton size="sm" shape="rounded" onClick={() => setLoginOpen(true)}>
                <LogIn size={14} />
                <span className="text-xs">登录</span>
              </GlassButton>
            )}
          </div>
        </div>

        {/* Split panels */}
        <div className="flex-1 flex gap-2 px-2 pb-1 min-h-0">
          {/* Left: Chat */}
          <div className={`${canvasVisible ? "w-1/2" : "w-full max-w-3xl mx-auto"} rounded-2xl bg-black/30 border border-white/8 backdrop-blur-sm overflow-hidden transition-all`}>
            <ChatPanel />
          </div>
          {/* Right: Canvas */}
          {canvasVisible && (
            <div className="w-1/2 rounded-2xl bg-black/30 border border-white/8 backdrop-blur-sm overflow-hidden">
              <CanvasPanel />
            </div>
          )}
        </div>

        {/* Status bar */}
        <StatusBar />
      </div>

      {/* Modals */}
      <LoginModal open={loginOpen} onClose={() => setLoginOpen(false)} />
      <HistoryDrawer open={historyOpen} onClose={() => setHistoryOpen(false)} />
    </div>
  );
}

export default App;
