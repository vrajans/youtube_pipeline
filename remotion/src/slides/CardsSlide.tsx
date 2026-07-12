import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";
import { SlideData } from "../types";
import { AnimatedCard } from "../components/AnimatedCard";
import { SLIDE_PADDING } from "../safeZone";

interface Props { slide: SlideData; accent: string; bg: string; }

export const CardsSlide: React.FC<Props> = ({ slide, accent, bg }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const headIn = spring({ frame, fps, config: { damping: 20, stiffness: 130 }, durationInFrames: 18 });

  const headingParts = (slide.heading ?? "").split("|");
  const cards = slide.cards ?? [];

  return (
    <div style={{ padding: SLIDE_PADDING, display: "flex", flexDirection: "column" }}>

      {/* Heading — one or two lines */}
      {headingParts.map((part, i) => (
        <div key={i} style={{
          fontSize: i === 0 ? 46 : 68,
          fontWeight: 900,
          color: i === 0 ? "#9FA8DA" : "#FFFFFF",
          fontFamily: "'Arial Black', Arial, sans-serif",
          opacity: interpolate(headIn,[0,1],[0,1]),
          transform: `translateY(${interpolate(headIn,[0,1],[25,0])}px)`,
          textTransform: "uppercase", lineHeight: 1.1,
          marginBottom: i === 0 ? 2 : 14,
        }}>
          {part.trim()}
        </div>
      ))}

      {/* Subheading */}
      {slide.subheading && (
        <div style={{
          fontSize: 32, color: "#9FA8DA", fontFamily: "Arial, sans-serif",
          marginBottom: 10, lineHeight: 1.3,
          opacity: interpolate(headIn,[0,1],[0,1]),
        }}>
          {slide.subheading}
        </div>
      )}

      {/* Divider */}
      <div style={{
        height: 3, background: accent, opacity: 0.45,
        marginBottom: 16,
        transform: `scaleX(${interpolate(headIn,[0,1],[0,1])})`,
        transformOrigin: "left",
      }} />

      {/* Cards */}
      {cards.map((card, i) => (
        <AnimatedCard
          key={i}
          title={card.title}
          body={card.body}
          accent={card.color}
          bg={card.bg ?? "#152040"}
          delay={10 + i * 11}
          titleSize={36}
          bodySize={27}
        />
      ))}

      {/* Warning card */}
      {slide.warning_card && (
        <AnimatedCard
          title={slide.warning_card.title}
          body={slide.warning_card.body}
          accent={slide.warning_card.color}
          bg={slide.warning_card.bg ?? "#1A0505"}
          delay={10 + cards.length * 11}
          titleSize={36}
          bodySize={27}
        />
      )}

      {/* Tagline */}
      {slide.tagline && (
        <div style={{
          marginTop: 14, fontSize: 32, fontWeight: 700, color: "#9FA8DA",
          fontFamily: "Arial, sans-serif", lineHeight: 1.35,
          opacity: interpolate(
            spring({ frame: frame-(10+cards.length*13), fps, config: { damping: 18 }, durationInFrames: 14 }),
            [0,1],[0,1]
          ),
        }}>
          {slide.tagline}
        </div>
      )}
    </div>
  );
};
