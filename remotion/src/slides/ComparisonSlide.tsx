import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";
import { SlideData } from "../types";
import { SLIDE_PADDING } from "../safeZone";

interface Props { slide: SlideData; accent: string; }

export const ComparisonSlide: React.FC<Props> = ({ slide, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const headIn  = spring({ frame,          fps, config: { damping: 20, stiffness: 130 }, durationInFrames: 18 });
  const leftIn  = spring({ frame: frame-10, fps, config: { damping: 18, stiffness: 110 }, durationInFrames: 18 });
  const vsIn    = spring({ frame: frame-22, fps, config: { damping: 20, stiffness: 150 }, durationInFrames: 12 });
  const rightIn = spring({ frame: frame-28, fps, config: { damping: 18, stiffness: 110 }, durationInFrames: 18 });
  const tagIn   = spring({ frame: frame-42, fps, config: { damping: 18, stiffness: 100 }, durationInFrames: 16 });

  const left  = slide.left_card;
  const right = slide.right_card;

  return (
    <div style={{ padding: SLIDE_PADDING, display: "flex", flexDirection: "column" }}>

      {/* Heading */}
      <div style={{
        fontSize: 56, fontWeight: 900, color: accent,
        fontFamily: "'Arial Black', Arial, sans-serif",
        opacity: interpolate(headIn,[0,1],[0,1]),
        transform: `translateY(${interpolate(headIn,[0,1],[25,0])}px)`,
        textTransform: "uppercase", letterSpacing: 1, marginBottom: 12,
        lineHeight: 1.1,
      }}>
        {slide.heading}
      </div>

      {/* Divider */}
      <div style={{
        height: 3, background: accent, opacity: 0.45,
        marginBottom: 22,
        transform: `scaleX(${interpolate(headIn,[0,1],[0,1])})`,
        transformOrigin: "left",
      }} />

      {/* Left card */}
      {left && (
        <div style={{
          borderRadius: 10, background: left.bg ?? "#1A0A2E",
          border: `2px solid ${left.color}`, overflow: "hidden",
          display: "flex",
          opacity:   interpolate(leftIn,[0,1],[0,1]),
          transform: `translateX(${interpolate(leftIn,[0,1],[-60,0])}px)`,
          marginBottom: 8,
        }}>
          <div style={{ width: 8, background: left.color, flexShrink: 0 }} />
          <div style={{ padding: "16px 20px 18px" }}>
            <div style={{
              fontSize: 34, fontWeight: 800, color: left.color,
              fontFamily: "'Arial Black', Arial, sans-serif",
              textTransform: "uppercase", marginBottom: 8, lineHeight: 1.1,
            }}>{left.title}</div>
            <div style={{ fontSize: 30, color: "#E8EAF6", fontFamily: "Arial, sans-serif", lineHeight: 1.4 }}>
              {left.body}
            </div>
          </div>
        </div>
      )}

      {/* VS label */}
      <div style={{
        textAlign: "center", fontSize: 44, fontWeight: 900,
        color: "#3D4470",
        fontFamily: "'Arial Black', Arial, sans-serif",
        opacity: interpolate(vsIn,[0,1],[0,1]),
        transform: `scale(${interpolate(vsIn,[0,1],[0.5,1])})`,
        margin: "6px 0",
      }}>
        {slide.vs_label ?? "VS"}
      </div>

      {/* Right card */}
      {right && (
        <div style={{
          borderRadius: 10, background: right.bg ?? "#0A1A0A",
          border: `2px solid ${right.color}`, overflow: "hidden",
          display: "flex",
          opacity:   interpolate(rightIn,[0,1],[0,1]),
          transform: `translateX(${interpolate(rightIn,[0,1],[60,0])}px)`,
          marginBottom: 18,
        }}>
          <div style={{ width: 8, background: right.color, flexShrink: 0 }} />
          <div style={{ padding: "16px 20px 18px" }}>
            <div style={{
              fontSize: 34, fontWeight: 800, color: right.color,
              fontFamily: "'Arial Black', Arial, sans-serif",
              textTransform: "uppercase", marginBottom: 8, lineHeight: 1.1,
            }}>{right.title}</div>
            <div style={{ fontSize: 30, color: "#E8EAF6", fontFamily: "Arial, sans-serif", lineHeight: 1.4 }}>
              {right.body}
            </div>
          </div>
        </div>
      )}

      {/* Tagline */}
      {slide.tagline && (
        <div style={{
          fontSize: 40, fontWeight: 700, color: "#FFD54F",
          fontFamily: "'Arial Black', Arial, sans-serif",
          opacity: interpolate(tagIn,[0,1],[0,1]),
          transform: `translateY(${interpolate(tagIn,[0,1],[20,0])}px)`,
          lineHeight: 1.3,
        }}>
          {slide.tagline}
        </div>
      )}
    </div>
  );
};
