import React from "react";
import { useCurrentFrame, spring, useVideoConfig, interpolate } from "remotion";
import { SlideData } from "../types";
import { AnimatedArrow } from "../components/AnimatedArrow";
import { SLIDE_PADDING } from "../safeZone";

interface Props { slide: SlideData; accent: string; }

export const FlowSlide: React.FC<Props> = ({ slide, accent }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const headIn = spring({ frame, fps, config: { damping: 20, stiffness: 130 }, durationInFrames: 18 });
  const steps  = slide.steps ?? [];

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
        marginBottom: 18,
        transform: `scaleX(${interpolate(headIn,[0,1],[0,1])})`,
        transformOrigin: "left",
      }} />

      {/* Steps */}
      {steps.map((step, i) => {
        const delay  = 10 + i * 12;
        const prog   = spring({ frame: frame-delay, fps, config: { damping: 18, stiffness: 110 }, durationInFrames: 18 });
        const isLast = i === steps.length - 1;

        return (
          <React.Fragment key={i}>
            <div style={{
              borderRadius: 10, background: "#152040",
              border: `2px solid ${step.color}`, overflow: "hidden",
              display: "flex",
              opacity:   interpolate(prog,[0,1],[0,1]),
              transform: `translateY(${interpolate(prog,[0,1],[50,0])}px)`,
            }}>
              <div style={{ width: 8, background: step.color, flexShrink: 0 }} />
              <div style={{ padding: "14px 18px 16px" }}>
                <div style={{
                  fontSize: 36, fontWeight: 800, color: step.color,
                  fontFamily: "'Arial Black', Arial, sans-serif",
                  textTransform: "uppercase", letterSpacing: 0.5, marginBottom: 5,
                  lineHeight: 1.1,
                }}>
                  {step.title}
                </div>
                <div style={{
                  fontSize: 28, color: "#E8EAF6",
                  fontFamily: "Arial, sans-serif", lineHeight: 1.35,
                }}>
                  {step.body}
                </div>
              </div>
            </div>

            {!isLast && <AnimatedArrow color={step.color} delay={delay + 12} />}
          </React.Fragment>
        );
      })}

      {/* Repeat label */}
      {slide.repeat_label && (
        <div style={{
          marginTop: 12,
          background: accent + "22",
          border: `2px solid ${accent}`,
          borderRadius: 10, padding: "10px 22px",
          fontSize: 34, fontWeight: 700, color: "#FFFFFF",
          fontFamily: "'Arial Black', Arial, sans-serif",
          textAlign: "center",
        }}>
          {slide.repeat_label}
        </div>
      )}
    </div>
  );
};
