# Content Provenance Research: Why Is Nobody Doing This for Videos, Audio, Docs, etc.?

## Executive Summary

Content provenance / blockchain timestamping for non-image file types **does exist** but is fragmented, immature, and far from mainstream. Two tracks:

1. **C2PA / Content Credentials** — industry standard (Adobe, Microsoft, Google) that embeds provenance into files. Expanding beyond images but adoption still early.
2. **Blockchain timestamping** — hash-based services (ScoreDetect, OpenTimestamps) that can timestamp ANY file type but are file-agnostic (they just hash it).

Neither has achieved meaningful adoption for videos, audio, presentations, spreadsheets, or notes.

---

## What Services Exist Today (By File Type)

### Video Provenance
**What exists:**
- C2PA supports video: MP4, MOV, AVI in the c2pa-rs SDK
- Sony PXW-Z300: world's first camcorder with C2PA support (5 cameras total)
- Numbers Protocol / Capture App: blockchain camera app on Filecoin/IPFS
- Prover.io: attempted "video verification on blockchain" via ICO (2017) — **now dead**, token at $0.00
- ScoreDetect: can hash-timestamp video files

**What's missing:**
- YouTube has NO C2PA support (Google says "exploring," no timeline)
- Vimeo, TikTok: no support
- No mainstream video platform preserves or displays Content Credentials

### Audio Provenance (Podcasts, Music, Voice)
**What exists:**
- C2PA supports audio: WAV, MP3, M4A, OGG Vorbis (new in 2.3)
- Permacast: decentralized podcast platform on Arweave (permanent storage)
- ScoreDetect: can hash-timestamp audio files

**What's missing:**
- No major podcast platform (Spotify, Apple Podcasts) supports C2PA
- No DAW (Pro Tools, Logic, Ableton) embeds Content Credentials
- No music distribution platform (DistroKid, TuneCore) has provenance integration

### Document Provenance (Word, Google Docs, PDFs)
**What exists:**
- C2PA supports PDF in SDK
- C2PA 2.3 supports OOXML/ODF (Word, Excel, PPT) — in SPEC but NOT yet in SDK
- Microsoft 365 + Copilot: C2PA metadata in AI-generated content only
- Zoho Sign: blockchain-based timestamping for signed documents
- Graphite Docs: blockchain Google Docs alternative — **shut down Aug 2020** (3,000 users, 1 paying customer)

**What's missing:**
- Microsoft's integration is ONLY for AI-generated content (Copilot). No human-authored doc support.
- Google Docs/Sheets/Slides: ZERO provenance features
- No word processor proves human authorship

### Presentation Provenance (PowerPoint, Keynote, Google Slides)
**What exists:**
- C2PA spec technically covers .pptx (ZIP-based OOXML)
- Microsoft Copilot watermarking for AI-generated slides
- Hash-based timestamping (ScoreDetect, OpenTimestamps)

**What's missing:**
- ZERO dedicated services for presentations
- Keynote and Google Slides: nothing
- No presentation software has built-in Content Credentials

### Spreadsheet Provenance (Excel, Google Sheets)
**What exists:**
- Blockchain For Sheet: Google Workspace add-on — testnet only, not production
- GearChain: integrates with Google Sheets/Excel for asset tracking
- C2PA spec covers .xlsx

**What's missing:**
- No mainstream spreadsheet has built-in provenance
- The concept is essentially nonexistent in practice

### Note Provenance (Notion, Obsidian, Apple Notes)
**What exists:**
- **Absolutely nothing.** No plugins, no integrations, nothing.

**What's missing:**
- Everything. Notes are continuously edited, making point-in-time provenance conceptually challenging.

---

## Why Hasn't Anyone Built This Successfully?

### Technical Barriers

| Barrier | Detail |
|---------|--------|
| **File size** | Videos/presentations can be GBs. Hashing is fast but workflow adds friction. |
| **Versioning problem** | Docs/spreadsheets/notes are edited continuously. A timestamp proves ONE snapshot. Each edit needs new timestamp. |
| **Format diversity** | DOCX, PPTX, XLSX, ODP, PAGES, KEY, NUMBERS, plus cloud-native formats — universal support is very hard. |
| **Platform stripping** | Social media strips metadata on upload. YouTube, Twitter, Facebook remove Content Credentials during re-encoding. |
| **Cloud-native content** | Google Docs, Notion don't produce "files" — they're live database-backed documents. There's no file to hash. |
| **Interoperability** | No universal way to capture, preserve, and verify provenance as media moves across the fractured ecosystem. |

### Business Model Challenges

| Challenge | Detail |
|-----------|--------|
| **Willingness to pay ≈ $0** | Graphite Docs: 3,000 users, 1 paying customer before shutdown. |
| **OriginStamp pivoted AWAY** | Retired its timestamp dashboard May 2025. Pivoted to AI. Standalone timestamping is not commercially viable. |
| **Prover.io is dead** | ICO in 2017 for video blockchain verification. Token worthless, no updates in years. |
| **Free alternatives** | OpenTimestamps is free and anchors to Bitcoin. Hard to compete with free. |
| **Infrastructure ≠ product** | Timestamping is infrastructure, but infrastructure needs massive scale to monetize. |

### Adoption Barriers

| Barrier | Detail |
|---------|--------|
| **User literacy** | People don't understand provenance or why they'd want it. |
| **Missing device support** | Apple & Android default cameras don't embed Content Credentials. |
| **Easy removal** | Any edit in non-supporting software breaks the chain. Removal goes unnoticed. |
| **Privacy concerns** | Content Credentials reveal creator info, tools, location — tension with anonymity. |

---

## Startups That Tried and FAILED

| Startup | What They Did | Outcome |
|---------|--------------|---------|
| **Graphite Docs** | Blockchain Google Docs alternative | Shut down Aug 2020. 3K users, 1 paying customer. |
| **Prover.io** | Video verification on blockchain (ICO) | Dead. Token at $0.00. No updates since 2018. |
| **OriginStamp** | Academic blockchain timestamping | Retired timestamp dashboard May 2025. Pivoted to AI. |
| **Choon / Musicoin** | Blockchain music streaming | Both shut down / inactive. |

**Still operating but niche:**
- **ScoreDetect** — active, positioned as OriginStamp replacement, any file type
- **Numbers Protocol** — active, image/video provenance on Filecoin
- **OpenTimestamps** — active, free, open-source, file-agnostic

---

## C2PA File Type Support (Current State)

| Category | Formats | Status |
|----------|---------|--------|
| **Images** | JPEG, PNG, WebP, AVIF, HEIC, TIFF, DNG, SVG, GIF | Mature — cameras & software shipping |
| **Video** | MP4, MOV, AVI | In SDK; Sony cameras shipping |
| **Audio** | WAV, MP3, M4A, OGG Vorbis | In SDK; no platform adoption |
| **Documents** | PDF | In SDK |
| **Office docs** | OOXML, ODF (.docx, .xlsx, .pptx) | In SPEC (2.3) but NOT in SDK yet |
| **EPUB** | EPUB | In SPEC but NOT in SDK yet |
| **Plain text** | Via Unicode Variation Selectors | New in spec 2.3; not in SDK |

**Key gap:** The specification is ahead of implementation. Office formats are defined in spec but not yet in open-source tools.

---

## Microsoft's Actual Plans

**What Microsoft IS doing:**
- Co-creator of C2PA (the chair is Microsoft's Director of Media Provenance)
- Embedding C2PA metadata in AI-generated content (Copilot) in Word, PowerPoint, Excel, Outlook
- LinkedIn displays Content Credentials icon
- Bing integrates C2PA for image search

**What Microsoft is NOT doing:**
- No Content Credentials for manually-authored (non-AI) documents
- No "sign this document with Content Credentials" feature
- Integration is limited to labeling AI-generated content, not proving human authorship

**The potential:** Microsoft has 345M+ commercial Office customers. If they activated Content Credentials for all documents, it would be instantly ubiquitous. But they haven't.

---

## The Fundamental Problem

> Content provenance has been treated as an anti-deepfake / anti-AI tool, focused almost entirely on images. The broader use case — proving that a human created a document, video, or note at a specific time — has been ignored because there's no business model, no user demand, and significant technical complexity with versioned/cloud-native content.

---

## Sources
- [C2PA 2.3 Specification](https://spec.c2pa.org/specifications/specifications/2.3/specs/C2PA_Specification.html)
- [c2pa-rs Supported Formats](https://github.com/contentauth/c2pa-rs/blob/main/docs/supported-formats.md)
- [State of Content Authenticity 2026](https://contentauthenticity.org/blog/the-state-of-content-authenticity-in-2026)
- [Google C2PA Blog](https://blog.google/technology/ai/google-gen-ai-content-transparency-c2pa/)
- [Sony Video Authenticity](https://www.cined.com/sony-video-authenticity-solution-for-broadcasters-and-news-organisations-announced/)
- [Microsoft 365 AI Watermarks](https://windowsnews.ai/article/microsoft-365-ai-watermark-policy-how-microsoft-balances-innovation-with-transparency.403228)
- [CDT: Promise and Risk of Provenance](https://cdt.org/insights/the-promise-and-risk-of-digital-content-provenance/)
- [Privacy Guides: Digital Provenance](https://www.privacyguides.org/articles/2025/05/19/digital-provenance/)
- [OpenTimestamps](https://opentimestamps.org/)
- [ScoreDetect](https://www.scoredetect.com/)
- [Numbers Protocol](https://www.numbersprotocol.io/)
- [Graphite Docs Post-Mortem](https://www.failory.com/interview/graphite-docs)
- [OriginStamp](https://originstamp.com/)
- [Prover.io on Crunchbase](https://www.crunchbase.com/organization/prover-io)
- [NSA/CISA Content Credentials Guidance](https://media.defense.gov/2025/Jan/29/2003634788/-1/-1/0/CSI-CONTENT-CREDENTIALS.PDF)
