# Decision log

Every protocol decision, with the data it was based on. Test data is never a basis for a decision. Newest entries go at the bottom.

| Date | Decision | Based on | By |
|---|---|---|---|
| 2026-10-22 | Speaker split fixed with seed 42: 14 train, 4 validation, 6 test (`configs/split.json`) | Speaker IDs only, before any data | Ammar |
| 2026-10-22 | Keep Whisper Small for A and C; no Whisper Base fallback | GPU profile, peak 2.14 to 2.68 GB (`logs/gpu_profile.json`) | Ammar |
| 2026-10-22 | The scorer does no automatic clitic splitting; the transcription guide decides clitic spacing | Proposal section 4.2 | Ammar |
| 2026-10-22 | Diary manifest adds `source_recording`, `wav_path`, `mixed_language`, `second_annotated`, `status` and `exclusion_reason`; transcripts are kept in a separate file keyed by `clip_id` and `transcript_version` | Reporting needs in proposal sections 4.1 to 4.3 | Ammar |
| 2026-12-03 | English words are written in Latin script (proposal section 4.2); Arabic clitics on them stay in Arabic as a separate word; a fixed list of six established loanwords stays in Arabic script (`docs/transcription_guide.md`) | Recording D1, first-pass transcript (speaker ID not yet assigned; D1 must not become a test speaker) | Ammar |
| 2026-12-03 | Hesitations have two spellings, `اا` (vowel only) and `امم` (with a nasal), listed in `configs/scoring/hesitations.txt`; `ام` is never a hesitation spelling because it folds to أم; stretched words are written in their ordinary spelling | Recording D1, first-pass transcript (same restriction as above) | Ammar |
| 2026-12-03 | Whisper Medium added as systems A-M and C-M, under the same protocol and the same LoRA selection rules; A, B and C are always reported in full | Team request; GPU fits Medium inference and LoRA training | Ammar |
| 2026-12-03 | Pilot speakers get IDs P01, P02, ... and the partition `pilot`; they are never in `configs/split.json` and never become test speakers | Proposal phase 2 (pilot data only for drafting rules) | Ammar |
| 2026-12-03 | Inference dtype float16 added to `configs/protocol.json`, identical for every system | Fits 8 GB for Small and Medium | Ammar |
| 2026-12-03 | LoRA search space declared before any training run: Small at rank 8, 16 and 32 on q and v projections, rank 16 on all linear layers, rank 16 at a lower learning rate; Medium at rank 16 on q and v (`configs/lora/`) | GPU profile; no training data used | Ammar |
