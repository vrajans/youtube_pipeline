// ─── JSON schema exported by Python pipeline ──────────────────────────────────

export interface PillData {
  label: string;
  color: "purple" | "green" | "red" | "yellow" | "cyan" | "orange";
}

export interface CardData {
  title: string;
  body:  string;
  color: string;   // hex accent e.g. "#5C6BC0"
  bg?:   string;   // optional card bg override
}

export interface StepData {
  title: string;
  body:  string;
  color: string;
}

// ── Slide types ────────────────────────────────────────────────────────────────
export type SlideType =
  | "hook"        // big heading + pills + tagline
  | "flow_steps"  // numbered steps with animated arrows
  | "cards"       // stacked info cards
  | "impact"      // large impact text + cards below
  | "comparison"  // HYPE vs TRUTH or MYTH vs REALITY
  | "cta";        // call to action

export interface SlideData {
  id:              number;
  type:            SlideType;
  start_frame:     number;
  duration_frames: number;
  narration:       string;

  // Used by hook, impact, flow_steps, cards, comparison, cta
  heading?:        string;
  subheading?:     string;
  tagline?:        string;

  // hook
  pills?:          PillData[];

  // flow_steps
  steps?:          StepData[];
  repeat_label?:   string;   // e.g. "REPEAT until done"

  // cards / impact
  cards?:          CardData[];
  impact_lines?:   string[];  // large accent text lines
  warning_card?:   CardData;

  // comparison
  left_card?:      CardData;
  right_card?:     CardData;
  vs_label?:       string;

  // cta
  stop_card?:      CardData;
  start_card?:     CardData;
  action_card?:    CardData;
  channel_tag?:    string;
}

// ── Top-level JSON exported by Python ─────────────────────────────────────────
export interface ShortData {
  title:       string;
  series:      string;
  episode:     number;
  accent:      string;   // primary accent hex
  bg:          string;   // background hex
  channel:     string;
  fps:         number;   // 30
  audio_path:  string;   // relative to remotion/
  slides:      SlideData[];
}
