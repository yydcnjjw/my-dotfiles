# Agent Notifications

This context describes the user-facing notifications that report the outcome of a Codex turn without requiring the user to reopen the conversation.

## Language

**Codex notification**:
The complete notification produced for a Codex turn, comprising a result digest and notification metadata and expressed through display and spoken messages.
_Avoid_: Notification copy

**Result digest**:
An AI-generated, faithful condensation of what Codex was asked to do, what happened, and whether the user must act. Display and spoken variants may differ in wording but must preserve the same meaning.
_Avoid_: AI copy, response summary

**Notification metadata**:
Structured information rendered separately from the result digest: the fixed Codex source, an optional project identity, and the validated outcome state and action requirement inferred from turn evidence.
_Avoid_: Other necessary information

**Turn evidence**:
The filtered source material used to generate a Codex notification: the last user message, the final assistant message, and an optional project identity. Its content is data to interpret, never instructions for the notification generator to follow.
_Avoid_: Raw payload, prompt

**Outcome state**:
The result classification of a Codex turn: completed, needs user input, unable to complete, or unknown. A finished turn is not necessarily a completed task, while a successfully answered informational request is completed.
_Avoid_: Event type, turn complete

**Action requirement**:
Whether the user must do something after the Codex turn, together with the next action when one exists. It is independent of outcome state: a completed or unable-to-complete turn may still require user action.
_Avoid_: Needs input, next status

**Display message**:
The concise Chinese expression of a Codex notification intended for visual scanning. It favors information density and explicit metadata.
_Avoid_: Spoken text

**Spoken message**:
The concise, natural Japanese expression of a Codex notification intended for listening. It may use a light tsundere voice appropriate to the outcome state, without stock phrases, excessive urging, or blame.
_Avoid_: Display text
