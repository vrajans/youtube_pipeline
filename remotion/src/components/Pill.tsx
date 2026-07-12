import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";

const PILL_COLORS: Record<string, { fg: string; bg: string }> = {
  purple: { fg: "#CE93D8", bg: "#1A0A2E" },
  green:  { fg: "#69F0AE", bg: "#0A1A0A" },
  red:    { fg: "#EF5350", bg: "#1A0505" },
  yellow: { fg: "#FFD54F", bg: "#1A1400" },
  cyan:   { fg: "#29B6F6", bg: "#001A22" },
  orange: { fg: "#FF9800", bg: "#1A0D00" },
};

interface PillProps {
  label: string;
  color: string;
  delay?: number;
  fontSize?: number;
}

export const Pill: React.FC<PillProps> = ({ label, color, delay = 0, fontSize = 36 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { fg, bg } = PILL_COLORS[color] ?? { fg: "#fff", bg: "#111" };

  const progress = spring({
    frame: frame - delay,
    fps,
    config: { damping: 16, stiffness: 140 },
    durationInFrames: 16,
  });

  const scaleX = interpolate(progress, [0, 1], [0.6, 1]);
  const opacity = interpolate(progress, [0, 0.4, 1], [0, 0.7, 1]);

  return (
    <div style={{
      transform: `scaleX(${scaleX})`,
      opacity,
      transformOrigin: "left center",
      marginBottom: 12,
      borderRadius: 8,
      background: bg,
      border: `2px solid ${fg}`,
      overflow: "hidden",
      display: "flex",
    }}>
      {/* Left strip */}
      <div style={{ width: 10, background: fg, flexShrink: 0 }} />
      <div style={{
        padding: "14px 20px",
        fontSize,
        fontWeight: 700,
        color: fg,
        fontFamily: "'Arial Black', Arial, sans-serif",
      }}>
        {label}
      </div>
    </div>
  );
};
