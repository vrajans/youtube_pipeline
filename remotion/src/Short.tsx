import React from "react";
import {
  AbsoluteFill, Audio, Sequence, useVideoConfig, staticFile
} from "remotion";
import { ShortData, SlideData } from "./types";
import { Chrome }          from "./components/Chrome";
import { HookSlide }       from "./slides/HookSlide";
import { FlowSlide }       from "./slides/FlowSlide";
import { CardsSlide }      from "./slides/CardsSlide";
import { ImpactSlide }     from "./slides/ImpactSlide";
import { ComparisonSlide } from "./slides/ComparisonSlide";
import { CTASlide }        from "./slides/CTASlide";

// ── Slide router ──────────────────────────────────────────────────────────────
const SlideComponent: React.FC<{ slide: SlideData; accent: string; bg: string }> = ({
  slide, accent, bg,
}) => {
  const props = { slide, accent, bg };
  switch (slide.type) {
    case "hook":        return <HookSlide       {...props} />;
    case "flow_steps":  return <FlowSlide        {...props} />;
    case "cards":       return <CardsSlide       {...props} />;
    case "impact":      return <ImpactSlide      {...props} />;
    case "comparison":  return <ComparisonSlide  {...props} />;
    case "cta":         return <CTASlide         {...props} />;
    default:            return null;
  }
};

// ── Main composition ──────────────────────────────────────────────────────────
export const Short: React.FC<{ data: ShortData }> = ({ data }) => {
  const { fps } = useVideoConfig();

  const episodeLabel = `${data.series} . E${data.episode}`;

  return (
    <AbsoluteFill style={{ background: data.bg, fontFamily: "Arial, sans-serif" }}>

      {/* TTS audio — covers full video */}
      {data.audio_path && (
        <Audio src={staticFile(data.audio_path)} />
      )}

      {/* Chrome (episode label + accent bars) — always visible */}
      <Chrome
        accent={data.accent}
        episode={episodeLabel}
        channel={data.channel}
      />

      {/* Render each slide in its time window */}
      {data.slides.map((slide) => (
        <Sequence
          key={slide.id}
          from={slide.start_frame}
          durationInFrames={slide.duration_frames}
        >
          <AbsoluteFill style={{ background: data.bg }}>
            <Chrome
              accent={data.accent}
              episode={episodeLabel}
              channel={data.channel}
            />
            <SlideComponent
              slide={slide}
              accent={data.accent}
              bg={data.bg}
            />
          </AbsoluteFill>
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
