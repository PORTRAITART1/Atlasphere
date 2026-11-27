---
auto_generated: true
last_updated: 2026-11-27T03:40:44
---

# Available Skills

The following Skills are available in this project. Use `Editor.read()` to
load the full SKILL.md for detailed instructions when needed.

| Skill | Description | Path |
|-------|-------------|------|
| gateway-email | Read when the app needs to send transactional or notification email through the Atoms gateway, or when you need to create an email template or send/check an email while building. | /workspace/.atoms/skills/gateway-email/SKILL.md |
| gateway-trigger | Read when the app needs scheduled, recurring or cron-like jobs (daily reminders, periodic reports, cleanups) run through the Atoms gateway trigger service, or when you need to inspect trigger jobs while building. | /workspace/.atoms/skills/gateway-trigger/SKILL.md |
| funcsea-backend | Initialize a FuncSea template and use MCP resources for full-stack App development. | /workspace/.atoms/skills/funcsea-backend/SKILL.md |
| audio-generation | Read when you need text-to-speech audio assets such as narration, voice-over, walkthrough audio, or short spoken clips. | /workspace/.atoms/skills/audio-generation/SKILL.md |
| audio-transcription | Read when you need to transcribe a local audio file or an http(s) audio URL into text. | /workspace/.atoms/skills/audio-transcription/SKILL.md |
| chart-rendering | Read when you need to render Mermaid, PlantUML, D2, Graphviz, or similar diagrams into frontend-ready chart assets. | /workspace/.atoms/skills/chart-rendering/SKILL.md |
| document-extraction | Read when you need to convert Office files such as DOCX, XLSX, or PPTX into Markdown in the current work directory. | /workspace/.atoms/skills/document-extraction/SKILL.md |
| image-generation | Read when you need to generate or edit project image assets such as hero banners, product visuals, logos, icons, or transparent cutouts. | /workspace/.atoms/skills/image-generation/SKILL.md |
| image-understanding | Read when you need image understanding, OCR, or visual question answering for a local image or an http(s) image URL. | /workspace/.atoms/skills/image-understanding/SKILL.md |
| markdown-pdf-export | Read when you need to convert a local Markdown file into a print-first PDF for delivery, export, or sharing. | /workspace/.atoms/skills/markdown-pdf-export/SKILL.md |
| music-generation | Read when you need generated background music, instrumental BGM, ambience, jingles, or song/music assets from a text prompt. | /workspace/.atoms/skills/music-generation/SKILL.md |
| pdf-understanding | Read when you need to understand a local PDF, answer questions about it, or extract structured information from it. | /workspace/.atoms/skills/pdf-understanding/SKILL.md |
| promo-video-production | Produce a real Atoms project promotional video only for the platform-confirmed Overview Project Promo entry, including revisions of that same project. Uses Remotion. Ordinary video creation, music, subtitles and static end cards belong to video-project with FFmpeg. | /workspace/.atoms/skills/promo-video-production/SKILL.md |
| remotion-best-practices | Read alongside promo-video-production when writing, reviewing, validating, or exporting Remotion code in app/promo for an MGX-generated promo or designed multi-shot video, including compositions, props, deterministic animation, sequencing, assets, layout, captions, media handling, and render commands. | /workspace/.atoms/skills/remotion-best-practices/SKILL.md |
| video-editing | Edit existing videos with local FFmpeg trims and short audio/video overlap joins, or change visuals through a video model. Use video-project for story planning and join decisions, and video-effect for model prompt guidance. | /workspace/.atoms/skills/video-editing/SKILL.md |
| video-effect | Improve video prompts and diagnose visual results using model-specific guidance. Currently includes Seedance 2.0/2.5 guidance for both unified and native interfaces. Inherit the selected story and shot design; provide a complete prompt, reference roles or targeted correction advice without submitting generation or managing retries. | /workspace/.atoms/skills/video-effect/SKILL.md |
| video-generation | Execute video generation through the unified interface or explicitly selected native Seedance API, including query/recovery supported by that interface. Use video-project for scene organization, shared references and composition with separate audio, captions or static end cards. Only the platform-confirmed Overview Project Promo entry uses promo-video-production. | /workspace/.atoms/skills/video-generation/SKILL.md |
| video-project | Plan assembly, trims and hard-cut or short-overlap joins for supplied or uploaded video clips, or create and revise AI-generated stories with storyboard shots, shared references and named-shot revisions. Keep sources, dependencies, selected results and exports in a workspace project JSON. Use FFmpeg for simple clip assembly; also use its FFmpeg composition for music, captions and editable static end cards. Only the platform-confirmed Overview Project Promo entry uses promo-video-production. Use its creative guidance even for a brief standalone idea; prepared standalone prompts can go directly to video-generation without project tracking. | /workspace/.atoms/skills/video-project/SKILL.md |
| atoms-info | Read when user asks about Atoms platform QA/support questions (features, billing, Cloud & AI Wallet, share, etc). | /workspace/.atoms/skills/atoms-info/SKILL.md |
| automations | Prepare a scheduled-task configuration card when the user wants Atoms to repeat work in this Chat. Handle setup yourself; do not run the work now or build scheduling inside the generated app. | /workspace/.atoms/skills/automations/SKILL.md |
| ppt-design-core | Create and revise slide decks, presentations, PPT, keynotes and pitch decks as polished web projects using the existing presentation template. Read for slide design and visual review. | /workspace/.atoms/skills/ppt-design-core/SKILL.md |
