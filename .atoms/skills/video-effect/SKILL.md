---
name: video-effect
description: Improve video prompts and diagnose visual results using model-specific guidance. Currently includes Seedance 2.0/2.5 guidance for both unified and native interfaces. Inherit the selected story and shot design; provide a complete prompt, reference roles or targeted correction advice without submitting generation or managing retries.
alwaysApply: false
roles:
  - Alex
---

# Video effect guidance

Adapt an established creative plan into model-ready instructions and suggest corrections from observed results. [Video-project creative guidance](../video-project/references/creation.md) owns story, performance and audiovisual design, including a standalone clip starting from a one-line idea. Fill missing creative design there first, without requiring project tracking or a second script deliverable. An already complete, effective prompt can be adapted directly.

## Read by model

- For Seedance 2.0/2.5 prompt preparation, revision or result diagnosis, read [Seedance effect guidance](references/seedance.md). It covers unified and native interfaces; reuse guidance already read.
- No other model-specific effect guide is currently supplied. Do not apply Seedance expression conventions or capability limits to other models. Use project creative guidance for general design and the actual tool contract for parameters.

## Inputs and outputs

Read the current user requirements, selected Shot/generation unit, existing effective prompt, reference roles and selected model/interface. For diagnosis, also read the actual request and result evidence. Preserve actions, shot order, photography, timing intent and sound design. Add only necessary information; do not redirect the story or impose a template.

Return a complete usable prompt, the semantic role of each reference, and any necessary capability conflicts or correction advice. The final request must bind real assets, not just internal IDs or “generate from the storyboard above.” Keep verified effective wording. When capability is insufficient, identify the specific conflict and suggested difference; do not independently remove key story content, switch models or submit extra tasks.

## Expression and correction

For recurring characters, inherit the shared visual/voice assets, bindings and consistency plan established by `video-project`. Handle only shot-local expression, emotion, action, delivery and necessary prompt elaboration. A performance change must not reset appearance, wardrobe, voice identity or accent. Preserve this shot's character-to-reference mapping. Return missing assets or unsupported voice binding to the project layer; words such as “keep the same voice” are not an implemented API binding.

When a voice reference has been adopted, use its actual voice and remove self-invented timbre descriptions that conflict with it. Preserve explicit user voice requirements, this shot's dialogue and emotional delivery. Do not reject a usable reference or regenerate merely to match the Agent's invented voice adjectives.

With voice references and multiple speakers, link each utterance directly to its speaker, visual reference (if any), voice reference and dialogue. Do not rely only on an opening global map. For example: “The character in Image 2 uses the voice in Audio 2 to say: {this utterance}.” Labels must match the active interface contract and actual request order; use the corresponding label for a reference video's voice or a supported voice ID. Identify off-screen speakers explicitly instead of assigning their lines to visible characters. Attach emotional delivery to the utterance without changing voice identity. This disambiguates the prompt; it does not imply hard character-level binding by the API.

Adaptation does not require expansion. Preserve precise, detailed user wording. Only fill gaps, remove ambiguity/repetition or adapt to the actual model. Express chosen emotions and performance through observable actions, reactions, pauses and rhythm, retaining intensity and deliberate restraint. Do not substitute adjective piles for expression or lock every unspecified detail. Camera, environment, light and sound must support the selected focus; improving effects does not authorize extra plot or a different shooting approach.

State shared settings once and place action conditions where the action occurs. Repeat only necessary state at ambiguous joins, not every constraint in every shot. Prefer positive relationships; use a few exclusions only for actual ambiguity or observed errors. Use a separate negative-prompt field only if the active model/interface supports it; otherwise put necessary constraints in the complete prompt. Do not correct intentional oddities, transformations, freeze frames or rough aesthetics as defects.

Diagnose fidelity to intent, perceptible emotion, natural performance, audiovisual focus, pacing and closure together. Locate problems such as early reactions or lost pauses using footage evidence; distinguish design gaps, ambiguous expression and model noncompliance. Propose creative changes to the project layer. Reasonable variation in unspecified details is not failure; unseen content is unverified. Do not promise that a rewrite will improve the result.

## Interaction and spatial consistency

Inherit the project's [spatial relationships and cut states](../video-project/references/continuity.md#接触与空间关系). Describe key actions briefly as “initial pose and reachable target → approach and execution → reaction after completion.” Identify who uses which part on which target, and which way the acting body surface or tool face points. Bind body orientation, gaze and gesture targets separately; screen-left/right is supplementary. Add only conditions needed for the action to work, rather than repeating the target name or saying “correct direction.”

Photography follows the selected interaction. If visibility conflicts with orientation, put the project's chosen visible cues and allowed occlusions in the action paragraph, replacing conflicting requests to show every detail; appending “do not turn around” is insufficient. Bind “forward” to the target or travel direction where necessary, and explain essential relationships between the acting part and body/support. Facing the camera is not facing the target; do not prohibit every natural head turn. Side profiles, backs and partial occlusion are acceptable when the outcome remains readable. If a required detail is invisible from the chosen camera position, return the conflict to the project layer instead of independently rotating subjects, reversing equipment, adding shots or forcing exact distances.

The next shot in continuous narration inherits the preceding end state. Describe only necessary continuity and current changes; a reaction or dialogue does not automatically turn the body toward another character. Preserve direction, velocity trend and phase for continuing motion. Specify what stops or remains unchanged; “ends at a location” must not become stopping, freezing or restarting later. When preceding footage exists, continue from its actual connection state without replaying completed actions.

Keep the planned allocation of action and reaction time. After a brief action finishes, enter the designed next beat instead of stretching the action to fill time. If the action load does not fit the budget, propose a specific adjustment to the project layer; do not add plot or reorder shots. Native extension, first-frame constraints and ordinary references are distinct actual fields. Text cannot replace bindings or claim unsupported extra assets were supplied. Keep BGM absent unless requested; describe only the selected dialogue, sound effects and ambience.

## Boundaries

- This layer judges expression and which observed defects merit correction. `video-project` or the active standalone workflow owns execution, retry scope and budget.
- [Video-generation](../video-generation/SKILL.md) submits generation; [video-editing](../video-editing/SKILL.md) edits source footage. This Skill only guides: it does not submit tasks, poll or create correction rounds.
- The tool layer owns unified/native fields, media limits and recovery. An effect example does not establish that the current entry supports its mode.
- Defects require evidence. Distinguish observed problems from unverified content; a longer prompt is not proof of better output.
