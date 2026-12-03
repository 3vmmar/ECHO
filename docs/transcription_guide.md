# Transcription guide

A CODA-informed spelling guide for Egyptian Arabic diary clips (Habash, Diab and Rambow, 2012). Sections marked **Team decision** are still to be agreed. Record each agreement in `docs/decisions.md`.

## Ground rules

These come from the project proposal and are fixed.

- Transcribe from the audio only. Never start from ASR output.
- Write readable canonical spelling. Do not strip diacritics or fold letters by hand, because the scorer normalizes references and model outputs the same way.
- Log unintelligible or overlapping clips (`status = excluded` with a reason) and decide on them without looking at any model output.

## Clitics

**Team decision:** which clitics attach to their host word and which stand alone. The scorer does not split clitics, so this guide alone decides word boundaries.

## English words

Write English words in Latin script as spoken, as the proposal requires. The scorer lowercases them. Decided 2026-12-03 on pilot recording D1 (see `docs/decisions.md`).

- **Latin script:** any word or phrase the speaker says as English, including brand names (`clinical`, `black coffee`, `sugar free`, `skin care`, `diet pepsi`). Use standard English spelling, in lowercase. Write a compound as one word when English does (`pancake`, `lifestyle`, `makeup`).
- **Arabic clitics on an English word:** keep them in Arabic script as a separate word before it: `ال section`, `لل fried chicken`, `وال skin care`.
- **Established loanwords stay in Arabic script.** These are words in everyday Egyptian use with no common Arabic alternative. Only the words on this list qualify. Add a word only by team decision and record it in the decision log.

  | Arabic script | English source |
  |---|---|
  | موبايل | mobile |
  | توست | toast |
  | جيم | gym |
  | بروتين | protein |
  | فيلم | film |
  | سوشي | sushi |
  | إنترنت | internet |
  | تكنولوجيا | technology |
  | كمبيوتر | computer |
  | أتوبيس | bus |
  | مترو | metro |
  | تاكسي | taxi |
  | ميكروباص | microbus |
  | كاميرا | camera |
  | فيديو | video |
  | كافيه | café |

## Repetitions, fillers and hesitations

- Keep audible complete-word repetitions and lexical fillers.
- Non-lexical hesitation sounds have exactly two spellings, however long the sound lasts. The scorer drops both using `configs/scoring/hesitations.txt`. Decided 2026-12-03 on recording D1.

  | Sound | Write | Not |
  |---|---|---|
  | Vowel only ("aaa", "eh") | `اا` | ااا, اااااا |
  | With a nasal ("umm", "aaam") | `امم` | ام, اممم, ااااممممم |

  Never write a hesitation as `ام`: after Alef folding it is the same word as أم ("mother").
- Write a stretched word in its ordinary spelling: `بعدها`, not بعدهااااا; `يعني`, not يعنيييي. A drawn-out conjunction is written once: `و`, `ف`. A conjunction said twice as separate words is written twice.

## Numbers

**Team decision:** digits or words. The scorer converts digit glyphs and recognized number expressions to digits on both sides, but a consistent choice keeps references readable.

## Non-speech events

**Team decision:** how to mark laughter, coughs and background noise. These events are logged separately and are not scored as words.

## Second annotation and adjudication

- At least 25% of clips, sampled across speakers and partitions, are transcribed a second time independently, without seeing the first pass.
- Disagreements are adjudicated by listening.
- Word disagreement before adjudication is reported.
