// How a review is named on the Spec screen. The API stores who or how as text: "web" for a click in this app, a name for a person,
// and "via chat" for a review made in Claude Desktop (Session 38). "confirmed by via chat" reads wrongly, so chat gets its own wording.
// This only changes how the stored words are shown. Nothing here decides what a review is.
export const CHAT = "via chat";

// Also used for a spec's accepted pill: pass action "accepted" and the accepted_by name as `reviewed_by`.
export function reviewLabel(review: { action: string; reviewed_by: string }): string {
  if (review.reviewed_by === CHAT) return `${review.action[0].toUpperCase()}${review.action.slice(1)} in chat`; // "Confirmed in chat"
  return `${review.action} by ${review.reviewed_by}`;
}
