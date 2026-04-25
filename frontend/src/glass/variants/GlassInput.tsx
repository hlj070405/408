import { forwardRef, type InputHTMLAttributes } from "react";
import { LiquidGlass } from "../LiquidGlass";
import { getGlassSupport } from "./detect";

export interface GlassInputProps extends InputHTMLAttributes<HTMLInputElement> {
  size?: number;
  leading?: React.ReactNode;
  trailing?: React.ReactNode;
}

export const GlassInput = forwardRef<HTMLInputElement, GlassInputProps>(
  function GlassInput({ size = 56, leading, trailing, style, ...inputProps }, ref) {
    const support = getGlassSupport();
    const radius = size / 2;

    const content = (
      <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center",
        padding: `0 ${radius * 0.6}px`, gap: 12, boxSizing: "border-box" }}>
        {leading}
        <input ref={ref} {...inputProps}
          style={{ flex: 1, background: "transparent", border: "none", outline: "none",
            color: "inherit", fontSize: 16, height: "100%" }} />
        {trailing}
      </div>
    );

    if (support === "none") {
      return (
        <div style={{ position: "relative", width: "100%", height: size, borderRadius: radius,
          background: "rgba(255,255,255,0.15)", border: "1px solid rgba(255,255,255,0.3)",
          boxShadow: "0 4px 16px rgba(0,0,0,0.12)", ...style }}>
          {content}
        </div>
      );
    }

    if (support === "blur") {
      return (
        <div style={{ position: "relative", width: "100%", height: size, borderRadius: radius,
          background: "rgba(255,255,255,0.08)",
          backdropFilter: "blur(12px) saturate(1.3)", WebkitBackdropFilter: "blur(12px) saturate(1.3)",
          border: "1px solid rgba(255,255,255,0.45)",
          boxShadow: "0 0 0 1px rgba(180,210,255,0.25), 0 8px 32px rgba(20,30,60,0.22)", ...style }}>
          {content}
        </div>
      );
    }

    return (
      <LiquidGlass radius={radius} bezel={Math.min(10, size / 6)}
        displacementScale={Math.min(32, size / 2)} centerBlur={8} centerBlurRadius={1}
        style={{ height: size, ...style }}>
        {content}
      </LiquidGlass>
    );
  }
);
