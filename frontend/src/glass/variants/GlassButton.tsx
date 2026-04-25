import { forwardRef, useState, type ButtonHTMLAttributes } from "react";
import { LiquidGlass } from "../LiquidGlass";
import { getGlassSupport } from "./detect";

export interface GlassButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  shape?: "pill" | "rounded";
  size?: "sm" | "md" | "lg";
}

const SIZE_MAP = {
  sm: { h: 36, padX: 18, font: 13 },
  md: { h: 44, padX: 22, font: 14 },
  lg: { h: 56, padX: 28, font: 16 },
};

export const GlassButton = forwardRef<HTMLButtonElement, GlassButtonProps>(
  function GlassButton({ shape = "pill", size = "md", children, style, disabled, onClick, ...rest }, ref) {
    const support = getGlassSupport();
    const { h, padX, font } = SIZE_MAP[size];
    const radius = shape === "pill" ? h / 2 : 12;

    const [hover, setHover] = useState(false);
    const [active, setActive] = useState(false);

    const baseStyle: React.CSSProperties = {
      position: "relative", height: h, padding: `0 ${padX}px`, borderRadius: radius,
      border: "none", background: "transparent", color: "inherit", fontSize: font,
      fontWeight: 500, cursor: disabled ? "not-allowed" : "pointer",
      opacity: disabled ? 0.5 : 1, transition: "transform 0.15s ease",
      transform: active ? "scale(0.97)" : hover ? "scale(1.02)" : "scale(1)",
      display: "inline-flex", alignItems: "center", justifyContent: "center",
      gap: 8, userSelect: "none", ...style,
    };

    const handlers = {
      onPointerEnter: () => setHover(true),
      onPointerLeave: () => { setHover(false); setActive(false); },
      onPointerDown: () => setActive(true),
      onPointerUp: () => setActive(false),
    };

    if (support === "none") {
      return (
        <button ref={ref} disabled={disabled} onClick={onClick} {...handlers} {...rest}
          style={{ ...baseStyle, background: hover ? "rgba(255,255,255,0.22)" : "rgba(255,255,255,0.12)",
            border: "1px solid rgba(255,255,255,0.3)", boxShadow: "0 2px 8px rgba(0,0,0,0.15)" }}>
          <span style={{ position: "relative", zIndex: 1 }}>{children}</span>
        </button>
      );
    }

    if (support === "blur") {
      return (
        <button ref={ref} disabled={disabled} onClick={onClick} {...handlers} {...rest}
          style={{ ...baseStyle, ...(hover ? { background: "rgba(255,255,255,0.08)" } : {}),
            backdropFilter: "blur(12px) saturate(1.3)", WebkitBackdropFilter: "blur(12px) saturate(1.3)",
            border: "1px solid rgba(255,255,255,0.45)",
            boxShadow: "0 0 0 1px rgba(180,210,255,0.25), 0 4px 16px rgba(20,30,60,0.18)" }}>
          <span style={{ position: "relative", zIndex: 1 }}>{children}</span>
        </button>
      );
    }

    return (
      <button ref={ref} disabled={disabled} onClick={onClick} {...handlers} {...rest}
        style={{ ...baseStyle, padding: 0 }}>
        <LiquidGlass radius={radius} bezel={Math.min(8, h / 6)}
          displacementScale={Math.min(24, h / 2)} centerBlur={6} centerBlurRadius={1}
          style={{ height: h, width: "100%" }}>
          <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center",
            justifyContent: "center", padding: `0 ${padX}px`, gap: 8, boxSizing: "border-box",
            background: hover ? "rgba(255,255,255,0.08)" : "transparent",
            borderRadius: "inherit", transition: "background 0.15s ease" }}>
            {children}
          </div>
        </LiquidGlass>
      </button>
    );
  }
);
