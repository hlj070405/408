import { useState } from "react";
import { X } from "lucide-react";
import { GlassPanel, GlassButton } from "../glass";
import { login, register } from "../lib/api";

interface Props {
  open: boolean;
  onClose: () => void;
}

export function LoginModal({ open, onClose }: Props) {
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  const handleSubmit = async () => {
    setError("");
    if (!username.trim() || !password.trim()) {
      setError("请填写用户名和密码");
      return;
    }
    if (isRegister && !email.trim()) {
      setError("请填写邮箱");
      return;
    }
    setLoading(true);
    try {
      if (isRegister) {
        await register(username, email, password);
        await login(username, password);
      } else {
        await login(username, password);
      }
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "操作失败");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center">
      <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative z-10 w-80">
        <GlassPanel radius={20} bezel={8} centerBlur={4}>
          <div className="relative rounded-[20px] bg-slate-950/55 p-6 space-y-4">
            {/* Header */}
            <div className="flex items-center justify-between">
              <h2 className="text-white text-base font-medium">
                {isRegister ? "注册" : "登录"}
              </h2>
              <button onClick={onClose} className="text-white/50 hover:text-white transition">
                <X size={18} />
              </button>
            </div>

            {/* Fields */}
            <div className="space-y-3">
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="用户名"
                className="w-full bg-black/40 border border-white/20 rounded-xl px-4 py-2.5 text-sm text-white placeholder:text-white/40 outline-none focus:border-white/50 transition"
              />
              {isRegister && (
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="邮箱"
                  className="w-full bg-black/40 border border-white/20 rounded-xl px-4 py-2.5 text-sm text-white placeholder:text-white/40 outline-none focus:border-white/50 transition"
                />
              )}
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="密码"
                onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
                className="w-full bg-black/40 border border-white/20 rounded-xl px-4 py-2.5 text-sm text-white placeholder:text-white/40 outline-none focus:border-white/50 transition"
              />
            </div>

            {error && <p className="text-red-400 text-xs">{error}</p>}

            {/* Actions */}
            <div className="space-y-2">
              <button
                onClick={handleSubmit}
                disabled={loading}
                className="w-full bg-white/15 hover:bg-white/25 border border-white/25 rounded-xl px-4 py-2.5 text-sm text-white font-medium transition disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? "请稍候..." : isRegister ? "注册并登录" : "登录"}
              </button>
              <button
                onClick={() => { setIsRegister(!isRegister); setError(""); }}
                className="w-full text-center text-xs text-white/50 hover:text-white/80 transition py-1"
              >
                {isRegister ? "已有账号？去登录" : "没有账号？去注册"}
              </button>
            </div>
          </div>
        </GlassPanel>
      </div>
    </div>
  );
}
