import React from "react";
import { useCurrentFrame, interpolate, spring, useVideoConfig } from "remotion";

interface ChromeProps {
  accent:  string;
  episode: string;
  channel: string;
}

export const Chrome: React.FC<ChromeProps> = ({ accent, episode, channel }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const barIn = spring({ frame, fps, config: { damping: 20, stiffness: 180 }, durationInFrames: 12 });

  return (
    <>
      {/* Top accent bar */}
      <div style={{
        position: "absolute", top: 0, left: 0, right: 0, height: 12,
        background: accent, opacity: barIn, zIndex: 20,
      }} />

      {/* Bottom accent bar */}
      <div style={{
        position: "absolute", bottom: 0, left: 0, right: 0, height: 12,
        background: accent, opacity: barIn, zIndex: 20,
      }} />

      {/* Episode label — top-left, clear of 12px accent bar */}
      {/* top:50 → 22px on mobile screen; matches SAFE.left:80 */}
      <div style={{
        position: "absolute", top: 50, left: 80,
        fontSize: 28, fontWeight: 700, color: "#3D4470",
        opacity: barIn, zIndex: 21, letterSpacing: 2,
        fontFamily: "'Arial Black', Arial, sans-serif",
      }}>
        {episode}
      </div>

      {/* Channel name — top-centre, clear of YouTube right buttons */}
      <div style={{
        position: "absolute", top: 50, left: 0, right: 0,
        fontSize: 22, fontWeight: 500, color: "#3D4470",
        opacity: barIn, zIndex: 21,
        fontFamily: "Arial, sans-serif",
        textAlign: "center",
        letterSpacing: 1,
      }}>
        {channel}
      </div>
    </>
  );
};
