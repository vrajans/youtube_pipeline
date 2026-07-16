/**
 * safeZone.ts — Mobile-safe content boundaries for YouTube Shorts (1080×1920)
 *
 * Scale factor on typical phone (height-fill): 844 / 1920 ≈ 0.44
 *
 * YouTube Shorts overlays on mobile (in video-canvas pixels):
 *   Top    220px  — YouTube top bar + Chrome label clearance  → 97px on screen
 *   Bottom 460px  — like/comment/share, description, progress → 202px on screen
 *   Right  130px  — action buttons (like, comment, share)     → 57px on screen
 *   Left    80px  — breathing room from left edge             → 35px on screen
 *
 * Previous values (top:100, left:50) put content at 44px/22px from screen
 * edges — visually at 0,0 on mobile. These corrected values centre content
 * in the safe viewing zone.
 *
 * All slide content must stay within these bounds.
 */

export const SAFE = {
  top:    220,   // px from top of 1920px frame  (97px on mobile screen)
  right:  130,   // px from right — YouTube action buttons (57px on screen)
  bottom: 460,   // px from bottom — YouTube description/controls (202px on screen)
  left:    80,   // px from left — breathing room (35px on screen)
} as const;

/**
 * SAFE_STYLE — use this as the style prop on every slide's root <div>.
 *
 * position:absolute + top/left/right/bottom pins the div exactly to the safe
 * zone rectangle (870×1240px inside the 1080×1920 AbsoluteFill).
 * justifyContent:center vertically centres the flex children so content
 * floats in the middle of the visible area rather than hugging the top.
 *
 * Replace the old `padding: SLIDE_PADDING` approach in every slide component.
 */
export const SAFE_STYLE = {
  position:        "absolute" as const,
  top:             SAFE.top,
  left:            SAFE.left,
  right:           SAFE.right,
  bottom:          SAFE.bottom,
  display:         "flex",
  flexDirection:   "column" as const,
  justifyContent:  "center"  as const,
};

/** @deprecated use SAFE_STYLE instead */
export const SLIDE_PADDING =
  `${SAFE.top}px ${SAFE.right}px ${SAFE.bottom}px ${SAFE.left}px`;

/** Available content area in pixels */
export const CONTENT_H = 1920 - SAFE.top - SAFE.bottom;  // 1240px
export const CONTENT_W = 1080 - SAFE.left - SAFE.right;  //  870px
