import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";
import { SlideData } from "../types";
import { AnimatedCard } from "../components/AnimatedCard";
import { SLIDE_PADDING } from "../safeZone";

interface Props { slide: SlideData; accent: string; }

export const CTASlide: React.FC<Props> = ({ slide, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const stopIn   = spring({ frame,          fps, config: { damping: 18, stiffness: 120 }, durationInFrames: 18 });
  const arrowIn  = spring({ frame: frame-16, fps, config: { damping: 20, stiffness: 160 }, durationInFrames: 10 });
  const startIn  = spring({ frame: frame-24, fps, config: { damping: 18, stiffness: 120 }, durationInFrames: 18 });
  const divIn    = spring({ frame: frame-38, fps, config: { damping: 22, stiffness: 150 }, durationInFrames: 12 });
  const actionIn = spring({ frame: frame-46, fps, config: { damping: 18, stiffness: 110 }, durationInFrames: 18 });
  const tagIn    = spring({ frame: frame-60, fps, config: { damping: 18, stiffness: 100 }, durationInFrames: 14 });

  return (
    <div style={{ padding: SLIDE_PADDING, display: "flex", flexDirection: "column" }}>

      {/* STOP card */}
      {slide.stop_card && (
        <div style={{
          opacity:   interpolate(stopIn,[0,1],[0,1]),
          transform: `translateY(${interpolate(stopIn,[0,1],[40,0])}px)`,
          marginBottom: 10,
        }}>
          <AnimatedCard
            title={slide.stop_card.title}
            body={slide.stop_card.body}
            accent={slide.stop_card.color}
            bg="#1A0505"
            delay={0}
            titleSize={38}
            bodySize={28}
          />
        </div>
      )}

      {/* Arrow */}
      <div style={{
        display: "flex", justifyContent: "center",
        fontSize: 46, color: "#3D4470",
        opacity: interpolate(arrowIn,[0,1],[0,1]),
        transform: `translateY(${interpolate(arrowIn,[0,1],[-10,0])}px)`,
        marginBottom: 10,
      }}>
        ↓
      </div>

      {/* START card */}
      {slide.start_card && (
        <div style={{
          opacity:   interpolate(startIn,[0,1],[0,1]),
          transform: `translateY(${interpolate(startIn,[0,1],[40,0])}px)`,
          marginBottom: 18,
        }}>
          <AnimatedCard
            title={slide.start_card.title}
            body={slide.start_card.body}
            accent={slide.start_card.color}
            bg="#0A1A0A"
            delay={0}
            titleSize={38}
            bodySize={28}
          />
        </div>
      )}

      {/* Divider */}
      <div style={{
        height: 3, background: accent, opacity: 0.4,
        marginBottom: 18,
        transform: `scaleX(${interpolate(divIn,[0,1],[0,1])})`,
        transformOrigin: "left",
      }} />

      {/* Action card */}
      {slide.action_card && (
        <div style={{
          opacity:   interpolate(actionIn,[0,1],[0,1]),
          transform: `translateY(${interpolate(actionIn,[0,1],[30,0])}px)`,
          marginBottom: 16,
        }}>
          <AnimatedCard
            title={slide.action_card.title}
            body={slide.action_card.body}
            accent={slide.action_card.color}
            bg="#152040"
            delay={0}
            titleSize={38}
            bodySize={28}
          />
        </div>
      )}

      {/* Channel tag */}
      {slide.channel_tag && (
        <div style={{
          fontSize: 30, fontWeight: 700, color: "#9FA8DA",
          fontFamily: "Arial, sans-serif", lineHeight: 1.3,
          opacity: interpolate(tagIn,[0,1],[0,1]),
          transform: `translateY(${interpolate(tagIn,[0,1],[16,0])}px)`,
        }}>
          {slide.channel_tag}
        </div>
      )}
    </div>
  );
};
