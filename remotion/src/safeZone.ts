/**
 * safeZone.ts — Mobile-safe content boundaries for YouTube Shorts (1080×1920)
 *
 * YouTube Shorts overlays on mobile:
 *   Top    ~80px  — back button, mute icon
 *   Bottom ~460px — like/comment/share, channel name, description, progress bar
 *   Right  ~130px — like, comment, share, follow action buttons
 *   Left    ~50px — breathing room
 *
 * All slide content must stay within these bounds.
 */

export const SAFE = {
  top:    100,   // px from top of 1920px frame
  right:  140,   // px from right (YouTube action buttons)
  bottom: 480,   // px from bottom (YouTube description / controls)
  left:    50,   // px from left
} as const;

/** Shorthand padding string for top-level slide container */
export const SLIDE_PADDING =
  `${SAFE.top}px ${SAFE.right}px ${SAFE.bottom}px ${SAFE.left}px`;

/** Available content area in pixels */
export const CONTENT_H = 1920 - SAFE.top - SAFE.bottom;  // 1340px
export const CONTENT_W = 1080 - SAFE.left - SAFE.right;  //  890px
