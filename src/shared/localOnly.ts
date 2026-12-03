/**
 * This fork records and edits on this Mac only. It drops upstream's account and
 * sign-in, plans and upgrade prompts, share links, announcements, feedback and
 * error reports, update controls, and the first-launch reveal.
 *
 * Every place that would show one of them checks LOCAL_ONLY. localOnly.test.ts
 * fails when a component from one of those features, or one of their entry
 * point labels, renders anywhere without that check, so an upstream merge
 * cannot bring them back unnoticed.
 */
export const LOCAL_ONLY = true;
