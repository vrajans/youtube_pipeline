import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";

interface ArrowProps {
  color:  string;
  delay?: number;
}

export const AnimatedArrow: React.FC<ArrowProps> = ({ color, delay = 0 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const progress = spring({
    frame: frame - delay,
    fps,
    config: { damping: 20, stiffness: 200 },
    durationInFrames: 10,
  });

  const opacity = interpolate(progress, [0, 1], [0, 1]);
  const scaleY  = interpolate(progress, [0, 1], [0, 1]);

  return (
    <div style={{
      display: "flex", flexDirection: "column", alignItems: "center",
      margin: "2px 0",
      opacity,
      transform: `scaleY(${scaleY})`,
      transformOrigin: "top center",
    }}>
      {/* Arrow body */}
      <div style={{ width: 3, height: 20, background: color, borderRadius: 2 }} />
      {/* Arrowhead */}
      <div style={{
        width: 0, height: 0,
        borderLeft:  "10px solid transparent",
        borderRight: "10px solid transparent",
        borderTop:   `16px solid ${color}`,
      }} />
    </div>
  );
};
