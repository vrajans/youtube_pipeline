import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";

interface AnimatedCardProps {
  title:      string;
  body:       string;
  accent:     string;
  bg?:        string;
  delay?:     number;
  titleSize?: number;
  bodySize?:  number;
}

export const AnimatedCard: React.FC<AnimatedCardProps> = ({
  title, body, accent, bg = "#152040",
  delay = 0, titleSize = 36, bodySize = 27,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const progress = spring({
    frame: frame - delay, fps,
    config: { damping: 18, stiffness: 120, mass: 0.8 },
    durationInFrames: 18,
  });

  return (
    <div style={{
      transform:    `translateY(${interpolate(progress,[0,1],[60,0])}px)`,
      opacity:      interpolate(progress,[0,0.3,1],[0,0.6,1]),
      marginBottom: 13,
      borderRadius: 10, background: bg,
      border:       `2px solid ${accent}`,
      overflow:     "hidden", display: "flex",
    }}>
      {/* Left accent strip */}
      <div style={{ width: 8, background: accent, flexShrink: 0 }} />

      <div style={{ padding: "14px 18px 16px", flex: 1 }}>
        <div style={{
          fontSize: titleSize, fontWeight: 800, color: accent,
          fontFamily: "'Arial Black', Arial, sans-serif",
          lineHeight: 1.15, marginBottom: 7,
          textTransform: "uppercase", letterSpacing: 0.5,
        }}>
          {title}
        </div>
        <div style={{
          fontSize: bodySize, color: "#E8EAF6",
          fontFamily: "Arial, sans-serif", lineHeight: 1.4,
        }}>
          {body}
        </div>
      </div>
    </div>
  );
};
