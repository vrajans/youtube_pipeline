import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";
import { SlideData } from "../types";
import { AnimatedCard } from "../components/AnimatedCard";
import { SLIDE_PADDING } from "../safeZone";

interface Props { slide: SlideData; accent: string; }

export const ImpactSlide: React.FC<Props> = ({ slide, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const headIn = spring({ frame,         fps, config: { damping: 20, stiffness: 130 }, durationInFrames: 18 });
  const subIn  = spring({ frame: frame-8, fps, config: { damping: 18, stiffness: 110 }, durationInFrames: 16 });

  const lines = slide.impact_lines ?? [];
  const cards = slide.cards ?? [];

  return (
    <div style={{ padding: SLIDE_PADDING, display: "flex", flexDirection: "column" }}>

      {/* Heading */}
      <div style={{
        fontSize: 54, fontWeight: 900, color: "#EF5350",
        fontFamily: "'Arial Black', Arial, sans-serif",
        opacity: interpolate(headIn,[0,1],[0,1]),
        transform: `translateY(${interpolate(headIn,[0,1],[25,0])}px)`,
        textTransform: "uppercase", letterSpacing: 1, marginBottom: 4,
        lineHeight: 1.1,
      }}>
        {slide.heading}
      </div>

      {/* Subheading */}
      {slide.subheading && (
        <div style={{
          fontSize: 34, color: "#9FA8DA", fontFamily: "Arial, sans-serif",
          opacity: interpolate(subIn,[0,1],[0,1]),
          transform: `translateY(${interpolate(subIn,[0,1],[20,0])}px)`,
          marginBottom: 14, lineHeight: 1.3,
        }}>
          {slide.subheading}
        </div>
      )}

      {/* Impact lines */}
      {lines.map((line, i) => {
        const prog = spring({ frame: frame-(14+i*10), fps, config: { damping: 18, stiffness: 120 }, durationInFrames: 16 });
        return (
          <div key={i} style={{
            fontSize: 62, fontWeight: 900, color: "#EF5350",
            fontFamily: "'Arial Black', Arial, sans-serif",
            opacity: interpolate(prog,[0,1],[0,1]),
            transform: `translateY(${interpolate(prog,[0,1],[30,0])}px)`,
            textTransform: "uppercase", lineHeight: 1.1, marginBottom: 6,
          }}>
            {line}
          </div>
        );
      })}

      {lines.length > 0 && (
        <div style={{ height: 3, background: "#EF5350", opacity: 0.3, marginBottom: 18, marginTop: 6 }} />
      )}

      {/* Cards */}
      {cards.map((card, i) => (
        <AnimatedCard
          key={i}
          title={card.title}
          body={card.body}
          accent={card.color}
          bg={card.bg ?? "#152040"}
          delay={20 + i * 11}
          titleSize={34}
          bodySize={26}
        />
      ))}
    </div>
  );
};
