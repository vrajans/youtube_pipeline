import React from "react";
import { Composition } from "remotion";
import { Short }       from "./Short";
import { ShortData }   from "./types";

// Default demo data — overridden at render time by passing --props
const DEFAULT_DATA: ShortData = {
  title:      "AI Agents: What They Actually Do vs the Hype",
  series:     "S2",
  episode:    1,
  accent:     "#5C6BC0",
  bg:         "#060814",
  channel:    "Data & AI with Varath",
  fps:        30,
  audio_path: "audio/combined.mp3",
  slides: [
    {
      id: 1, type: "hook",
      start_frame: 0, duration_frames: 90,
      narration: "Everyone is building AI agents. Most are just if-else loops with an API key.",
      heading:    "EVERYONE IS BUILDING",
      subheading: "AI AGENTS.",
      pills: [
        { label: "HYPE: Replace all jobs.",    color: "purple" },
        { label: "TRUTH: A loop plus tools.",  color: "green"  },
      ],
      tagline: "Here is what a REAL agent does.",
    },
    {
      id: 2, type: "flow_steps",
      start_frame: 90, duration_frames: 90,
      narration: "An agent is a loop. Model reads a goal, picks a tool, runs it, reads the result.",
      heading: "AN AGENT IS A LOOP",
      steps: [
        { color: "#5C6BC0", title: "1. READ GOAL",   body: "What needs to be done?" },
        { color: "#CE93D8", title: "2. PICK TOOL",   body: "Which tool fits this step?" },
        { color: "#69F0AE", title: "3. RUN TOOL",    body: "Execute. Get the result." },
        { color: "#F0883E", title: "4. READ RESULT", body: "Did it work? Next step." },
      ],
      repeat_label: "REPEAT until done",
    },
    {
      id: 3, type: "cards",
      start_frame: 180, duration_frames: 90,
      narration: "The tools make it powerful. Search. Write a file. Query a database.",
      heading: "THE TOOLS MAKE IT|POWERFUL.",
      cards: [
        { color: "#29B6F6", title: "SEARCH",   body: "Web, docs, internal knowledge base." },
        { color: "#69F0AE", title: "FILE OPS", body: "Read, write, create any file." },
        { color: "#FFD54F", title: "DATABASE", body: "SQL, NoSQL, vector stores." },
        { color: "#CE93D8", title: "API CALL", body: "Any external service, on demand." },
      ],
      tagline: "Model decides which tool and when.",
    },
    {
      id: 4, type: "impact",
      start_frame: 270, duration_frames: 90,
      narration: "The hard part is not the model. It is reliability.",
      heading:    "THE HARD PART",
      subheading: "is not the model.",
      impact_lines: ["It is", "RELIABILITY."],
      cards: [
        { color: "#EF5350", title: "INFINITE LOOPS",      body: "Loops same tool until token limit." },
        { color: "#FFD54F", title: "HALLUCINATED OUTPUT", body: "Tool error? Agent invents result."  },
        { color: "#CE93D8", title: "SILENT FAILURES",     body: "Fails at step 3. Agent continues." },
      ],
    },
    {
      id: 5, type: "cards",
      start_frame: 360, duration_frames: 90,
      narration: "Production agents need guardrails. Max steps. Retry logic. Human checkpoints.",
      heading: "PRODUCTION AGENTS",
      subheading: "need guardrails.",
      cards: [
        { color: "#69F0AE", title: "MAX STEPS",         body: "Cap at N. Stop and report back."       },
        { color: "#FFD54F", title: "RETRY LOGIC",       body: "Fail? Retry 3x. Log errors always."    },
        { color: "#CE93D8", title: "HUMAN CHECKPOINTS", body: "Pause for human approval first."       },
      ],
      warning_card: { color: "#EF5350", title: "WITHOUT THESE", body: "Silent breakage at 3am.", bg: "#1A0505" },
    },
    {
      id: 6, type: "comparison",
      start_frame: 450, duration_frames: 90,
      narration: "The hype says agents replace workers. Truth: they replace repetitive steps.",
      heading: "THE REAL PICTURE",
      left_card:  { color: "#CE93D8", title: "THE HYPE SAYS",  body: "Agents replace workers. Full automation.",    bg: "#1A0A2E" },
      right_card: { color: "#69F0AE", title: "THE TRUTH IS",   body: "Agents replace repetitive steps. Humans guard them.", bg: "#0A1A0A" },
      vs_label: "VS",
      tagline: "The guardrail builder still wins.",
    },
    {
      id: 7, type: "cta",
      start_frame: 540, duration_frames: 90,
      narration: "Stop asking if AI replaces you. Start asking which task you hand to an agent this week.",
      stop_card:   { color: "#EF5350", title: "STOP ASKING",  body: "Will AI replace me?" },
      start_card:  { color: "#69F0AE", title: "START ASKING", body: "Which task can I give to an agent?" },
      action_card: { color: "#5C6BC0", title: "YOUR ACTION NOW", body: "Comment one task you would automate." },
      channel_tag: "Follow: Data & AI with Varath",
    },
  ],
};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Short"
    component={Short}
    durationInFrames={630}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={{ data: DEFAULT_DATA }}
    calculateMetadata={({ props }) => {
      const slides = (props as { data: ShortData }).data?.slides ?? [];
      if (slides.length > 0) {
        const last = slides.reduce((a, b) =>
          a.start_frame + a.duration_frames > b.start_frame + b.duration_frames ? a : b
        );
        return { durationInFrames: last.start_frame + last.duration_frames };
      }
      return { durationInFrames: 630 };
    }}
  />
);
