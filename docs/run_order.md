# Run order

Open the notebooks from `C:\ECHO` or `C:\ECHO\notebooks`. The default data folder is `C:\ECHO_DATA`. For a review, keep the original freezes and evaluation tables in place. Without these files, the ASR notebooks can launch training or inference.

## Review the archived results

1. Start with 00 and 01 for the corpus and scoring checks. In 02, leave `RUN_PILOT_INFERENCE = False` to review available pilot outputs.
2. Open 03 for the ten original training configurations and the saved model choices. In 04, review `results/tables/final_evaluation.json`. Leave `SHOW_TRANSCRIPTS = False` for a presentation.
3. Open 07 for the follow-up comparison in `results/tables/addendum_evaluation.json`. It includes seven more training configurations. Neither selection includes round 3. Some diagnostics require private audio manifests or saved predictions. A saved aggregate alone cannot reproduce these diagnostics.
4. In 05, leave all experiment switches off to inspect the saved vocal-style evaluation. The original run used a modified working tree. A later review cannot establish a clean historical freeze.
5. In 06, leave `CREATE_NEW_PLAN = False`. The first pair completed 20 corrections on ten validation clips. The anonymous summary is in `results/tables/usability_evaluation.json`. See [the study kit](usability_study/README.md).
6. Use the [local deliverables](../deliverables/) for the five-minute presentation, five-minute demonstration and ten-minute discussion.

## New experiments only

Keep historical data, predictions, run summaries, freezes and evaluations intact. Use a separate experimental workspace and data directory. Training requires the original input data, model cache and GPU. Clear private notebook outputs before sharing.

- **Pilot.** Enable `RUN_PILOT_INFERENCE` in 02 for new pilot predictions.
- **ASR.** In 03, complete validation and selection before freezing with a clean code commit. Record the freeze before running 04 once. The addendum in 07 has its own validation, freeze and one-time test, using the original decoding rules. Both evaluation rounds use the same held-out programmes.
- **Vocal style.** In 05, enable `PREPARE_INPUTS` and then `RUN_SELECTION` for their respective stages. Listen to the Egyptian recordings and check the manifest before setting `EGYPTIAN_CLIPS_REVIEWED = True` and entering its displayed digest in `REVIEWED_MANIFEST_HASH`. Use `REQUEST_FREEZE` only after review and `RUN_TEST` only after the freeze.
- **Usability.** Set `CREATE_NEW_PLAN = True` only for a new study with no earlier study files. Collect consent before each session.

## 7. Round 3: speech collected with the app

This is a separate protocol. The report and presentation make no round 3 performance claim.

New speakers either write a few lines about their day and read them aloud, one sentence per clip (`/collect`, read speech, R##), or talk freely while the person running the session types each clip's transcript from the audio (`/talk`, free speech, F##). See the 2026-12-07 and 2026-12-10 round-3 entries in `docs/decisions.md`.

- [ ] Collect: `python app/app.py`, then open `http://127.0.0.1:5000/collect` or `http://127.0.0.1:5000/talk` on the same laptop (the browser allows the microphone only on this address). One person at a time; **Next person** starts the next one. Each speaker gets the next R## or F## and a folder `C:\ECHO_DATA\collect\R##\` or `C:\ECHO_DATA\talk\F##\`.
- [ ] On `/talk`, a recording can take up to 3 minutes and is cut at its pauses into clips of 5 to 20 seconds. The speaker talks without reading, about something they did not write on `/collect`. Type each clip's transcript right after the recording is submitted, or press **Type the rest later**; clips still waiting appear on the first step under **Type them now**.
- [ ] Each evening: `python scripts/03i_collected.py` lists the sessions. For read speech, `python scripts/03i_collected.py --check all` decodes them with C-T and writes `R##_check.csv`; listen to the flagged clips and correct `R##_transcription_sheet.csv` (or empty the text and give the reason in notes). Free speech is not decoded: listen to its clips with a CHECK note and correct `F##_transcription_sheet.csv` once no clip of that session waits for a transcript. Then `python scripts/03i_collected.py --register all --annotator <initials> --listened` and `python scripts/04_check_corpus.py`.
- [ ] After the last collection day: stop the app (it keeps C-T on the GPU), commit the code, then `python scripts/07_train_lora.py t_r16_all_collected`. Compare its `full_val_wer` in `logs/runs/t_r16_all_collected.json` with C-T's 32.50%.
- [ ] Only if validation WER is lower, document a separate C-T3 freeze and one-time evaluation procedure before accessing test data.

## Adding data later

- Natural-speech speaker `S##`: `python scripts/03_convert_audio.py <file> S##`, transcribe, then `python scripts/03b_register_clips.py <clip folder> S## --annotator <initials>`.
- Reader `R##`: `python scripts/03d_cut_read_script.py <file> SC## D#`, check the flagged lines, then register with `--annotator script --environment read`.
- Add data only before the freeze; after it, data changes need a new, documented run.
