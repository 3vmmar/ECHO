# Recording the vocal-style clips

How to record the acted clips for the vocal-style classifier (notebook 05), following section 3.3 of the proposal: each speaker says **8 neutral sentences in 4 styles (happy, sad, angry, neutral), twice**. That is 64 short clips per speaker, about 10 to 15 minutes in all.

The label is the style the speaker was asked to act. It describes the voice, never how the speaker feels.

The sentences are in `configs/emotion_sentences.csv`. Since only two Egyptian speakers could record, they are evaluation speakers and the classifier is trained on English acted speech (decision of 2026-12-05, notebook 05). More Egyptian speakers are still welcome: each one adds a test speaker.

## 1. Who records

- Anyone who signs the consent form first. Record the person and their ID in the consent key in `C:\ECHO_DATA\consent\`.
- IDs are `S01` to `S24`, given in recruitment order. A person who already has an `S` ID (for example `S02`) keeps it; each new person takes the lowest free number. Every Egyptian vocal-style speaker is an evaluation speaker, whatever `configs/split.json` says about the ID.
- People with a read-speech ID (`R01`, `R02`, ...) do not record these clips. The data protocol keeps readers out of the `S` IDs.

## 2. Setup

- A quiet room with soft furnishings, no fan or air conditioner running, phone notifications off.
- The phone's voice recorder app. Hold the phone 15 to 20 cm from the mouth, slightly below it, and use the same phone for the whole session.
- Show the speaker the sentence sheet in section 6 on a second screen or on paper.
- Do a ten-second test recording first and listen to it: no clipping (distortion when loud), no background noise.

## 3. What to record

Eight files per speaker: one file per style for take 1, then one file per style for take 2.

In each file the speaker reads all 8 sentences in order, **in the same style**, with a **two-second pause** after each sentence. One file lasts about 35 seconds.

The order of the styles changes with the speaker number, so no style is always first or last. Take 2 uses the same order reversed.

| Speaker number | Take 1 order | Take 2 order |
|---|---|---|
| 1, 5, 9, 13, 17, 21 | neutral, happy, sad, angry | angry, sad, happy, neutral |
| 2, 6, 10, 14, 18, 22 | happy, angry, neutral, sad | sad, neutral, angry, happy |
| 3, 7, 11, 15, 19, 23 | sad, neutral, angry, happy | happy, angry, neutral, sad |
| 4, 8, 12, 16, 20, 24 | angry, sad, happy, neutral | neutral, happy, sad, angry |

Take a short break (a minute or two) between take 1 and take 2.

## 4. How to act the styles

- Change only the voice: pitch, loudness, speed and tone. Say the words exactly as written, with no added words, laughs, sighs or shouting.
- Act at a natural, everyday strength, as if saying the sentence to a friend. Not theatrical, not flat.
- **Neutral:** stating a plain fact.
- **Happy:** pleased about it, smiling while speaking.
- **Sad:** disappointed or down about it.
- **Angry:** annoyed or irritated about it.
- If a sentence goes wrong (wrong word, cough, noise), stop and record the whole file again. It is only 35 seconds.

## 5. Naming and storing the files

- Name each file `<speaker>_<style>_<take>`, for example `S07_sad_2.m4a`. Any common audio format is fine (m4a, wav, mp3, ogg, opus).
- Copy the eight files to `C:\ECHO_DATA\raw\emotion\<speaker>\`, for example `C:\ECHO_DATA\raw\emotion\S07\`. Never put them in the repository.
- `python scripts/03h_cut_emotion.py C:/ECHO_DATA/raw/emotion/S07` (or section 3 of notebook 05) splits each file at the pauses (sound within 20 dB of the loudest part counts as speech) into eight clips named `S07_E3_sad_2.wav` (speaker 7, sentence 3, sad, take 2) and registers them.
- If a recording has no clear pauses (the cutter prints `NOT CUT`), listen to it and write down the time where each of the first seven sentences ends, in seconds. Add them to `configs/emotion_manual_cuts.json` under the file name without extension, for example `"S03_neutral_1": [4, 7, 10, 14, 17, 21, 25]`, and run the cutter again.

Before anything is trained, a team member listens to every clip and marks a clip as excluded only for a technical or reading reason: wrong words, noise, clipping, or a style that was clearly not acted (for example a "sad" clip that sounds identical to the neutral one). This is decided by listening only, never from a model's output, and the reason goes in `exclusion_reason`.

## 6. Sheet for the speaker

<div dir="rtl" lang="ar">

### تعليمات التسجيل

- هتقرا نفس الجمل التمانية بأربع طرق: عادي، فرحان، زعلان، متضايق.
- اقرا الجمل بالترتيب، واسكت ثانيتين بعد كل جملة.
- غيّر صوتك بس، والكلام يفضل زي ما هو مكتوب بالظبط. من غير ضحك أو تنهيد أو زعيق، ومن غير ما تزود كلام.
- خليك طبيعي، كأنك بتقول الجملة لصاحبك.
- لو غلطت في جملة، وقّف وابدأ الملف من الأول.

### الجمل

1. أنا نازل السوق دلوقتي وراجع على طول
2. الأتوبيس وصل بدري النهارده الصبح
3. هو قاللي إنه هييجي يوم الخميس
4. الشنطة اللي على الكرسي ده بتاعتي
5. إحنا هنتغدى عند خالتي بكرة
6. الشبابيك كلها مفتوحة في الأوضة دي
7. أنا لسه مخلص الورق اللي طلبته
8. هما غيروا مكان المحطة الأسبوع اللي فات

</div>

## Why these sentences

- Everyday Egyptian Arabic statements with no emotional words, so each one can be said in any of the four styles and the words give no hint of the label.
- Five to seven words each, about two to three seconds when spoken.
- Spelling follows `docs/transcription_guide.md` (أتوبيس is on the loanword list).
- The same eight sentences for every speaker, as the proposal requires. The classifier therefore learns voice, not words, and results only show how it does on new speakers saying these sentences, not on natural diary speech.
