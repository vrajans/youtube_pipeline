import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";
import { SlideData } from "../types";
import { Pill } from "../components/Pill";
import { SLIDE_PADDING } from "../safeZone";

interface Props { slide: SlideData; accent: string; }

export const HookSlide: React.FC<Props> = ({ slide, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const headIn = spring({ frame,          fps, config: { damping: 20, stiffness: 130 }, durationInFrames: 20 });
  const subIn  = spring({ frame: frame-8,  fps, config: { damping: 18, stiffness: 110 }, durationInFrames: 18 });
  const divIn  = spring({ frame: frame-14, fps, config: { damping: 22, stiffness: 150 }, durationInFrames: 12 });
  const tagIn  = spring({ frame: frame-28, fps, config: { damping: 18, stiffness: 100 }, durationInFrames: 16 });

  return (
    <div style={{ padding: SLIDE_PADDING, display: "flex", flexDirection: "column" }}>

      {/* Main heading */}
      <div style={{
        fontSize: 50, fontWeight: 900, color: "#9FA8DA",
        fontFamily: "'Arial Black', Arial, sans-serif",
        opacity: interpolate(headIn, [0,1], [0,1]),
        transform: `translateY(${interpolate(headIn,[0,1],[30,0])}px)`,
        textTransform: "uppercase", letterSpacing: 1, marginBottom: 6,
        lineHeight: 1.1,
      }}>
        {slide.heading}
      </div>

      {/* Subheading — large impact */}
      {slide.subheading && (
        <div style={{
          fontSize: 76, fontWeight: 900, color: "#FFFFFF",
          fontFamily: "'Arial Black', Arial, sans-serif",
          opacity: interpolate(subIn, [0,1], [0,1]),
          transform: `translateY(${interpolate(subIn,[0,1],[30,0])}px)`,
          textTransform: "uppercase", letterSpacing: -1,
          lineHeight: 1.05, marginBottom: 20,
        }}>
          {slide.subheading}
        </div>
      )}

      {/* Divider */}
      <div style={{
        height: 3, background: accent,
        opacity: interpolate(divIn,[0,1],[0,0.55]),
        marginBottom: 22,
        transform: `scaleX(${interpolate(divIn,[0,1],[0,1])})`,
        transformOrigin: "left",
      }} />

      {/* Pills */}
      {(slide.pills ?? []).map((pill, i) => (
        <Pill key={i} label={pill.label} color={pill.color} delay={16 + i * 10} fontSize={32} />
      ))}

      {/* Tagline */}
      {slide.tagline && (
        <div style={{
          marginTop: 22, fontSize: 38, fontWeight: 700, color: "#9FA8DA",
          fontFamily: "Arial, sans-serif", lineHeight: 1.35,
          opacity: interpolate(tagIn, [0,1], [0,1]),
          transform: `translateY(${interpolate(tagIn,[0,1],[20,0])}px)`,
        }}>
          {slide.tagline}
        </div>
      )}
    </div>
  );
};
