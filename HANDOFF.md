# ECHO · DSAI 456 project handoff

Updated 18 December 2026 · Local workspace `C:\ECHO` · Branch `main` · Base commit `dc11611`

**Submitted 18 December 2026.** The metadata PDF and the presentation are on Moodle. The four-person rehearsal is still pending.

| Item | Record |
|---|---|
| Image | `ghcr.io/3vmmar/proj-g15:submission`, group g15, owner `3vmmar` |
| Digest | `sha256:00944b833c5a97cd35d7175853400c7e5ce47942e78c963db53e2202c5d4d153` |
| Access | Private, no linked repository, `m-fakhry` has Read (checked on the package settings page) |
| Metadata | [MD](deliverables/ECHO-Submission-Metadata.md) and [PDF](deliverables/ECHO-Submission-Metadata.pdf) |
| Re-pull test | Local copies deleted, pulled by digest (122 s), grader flags with fresh `/data` and `/out`: `/` 200 after 31 s, model ready after 157 s, 4.3 GB RAM, a 10 s clip transcribed in 15 s, corrected entry saved to `/out/diary`, `/data` clip listed, all pages 200, no errors in logs |
| Build | `python docker/prepare_context.py`, then `docker build` in `build/submission` from WSL (see [Dockerfile](docker/Dockerfile)) |

**Do not push, re-tag, delete or change the visibility of `proj-g15` until marks are published.** The graders record the digest at the cutoff. The checklist below is kept as the record of what was required.

## Files to use

The [defense package](deliverables/ECHO-Defense-Pack.zip) contains the eight files below. The ZIP is a snapshot. After any edits, re-export the matching PDF and refresh the archive.

| Deliverable | Editable | PDF |
|---|---|---|
| Six slides with timed speaker notes and an editable results chart | [PowerPoint](deliverables/ECHO-Presentation.pptx) | [Slides](deliverables/ECHO-Presentation.pdf) |
| Four-page script, demo sequence, fallback and discussion questions | [Word](deliverables/ECHO-Rehearsal-Guide.docx) | [Rehearsal guide](deliverables/ECHO-Rehearsal-Guide.pdf) |
| Eight-page project report | [Word](deliverables/ECHO-Project-Report.docx) | [Report](deliverables/ECHO-Project-Report.pdf) |
| Six-page research paper | [Word](deliverables/ECHO-Research-Paper.docx) | [Paper](deliverables/ECHO-Research-Paper.pdf) |

## Remaining submission steps

Follow the instructor’s *Project system submission* guidelines, especially sections 3, 4, 6 and 8–11, and the assignment’s additional attachment instruction. Check a box only after verifying the outcome. Stop at a failed check, fix it and repeat the affected tests. **Upload and verify the private image first. Then submit the completed metadata file and the presentation together.**

### 1. Confirm the grading setup

- [ ] Declare one kind, **`web`**, for the ECHO Flask diary. The proposed port is **5000** and health path is **`/`**. Confirm both against the final image. The batch and desktop examples do not apply.
- [ ] Confirm the group number from the Moodle PDF (`g` plus two digits), all four names and student IDs, the submission cutoff and one GitHub image owner. The owner builds, pushes and grants access from their own account. Never copy the example group, username or digest.
- [ ] Obtain the actual teaching GitHub username, GPU availability and CUDA version, and wall-clock limit from the course staff. The supplied text leaves these as placeholders. Do not assume GPU access or invent a time limit. Declare any extra resource needs and reasons on the form.
- [ ] The owner needs Docker and a free GitHub account. Create a [classic token with write:packages](https://github.com/settings/tokens/new?scopes=write:packages) only, without `repo`, expiring after the demo. Keep it in a private file outside Git and the Docker build context. Use `docker login ghcr.io -u <owner> --password-stdin` with the file piped to stdin. Never put the token in commands, the image, this handoff or the form. Revoke and replace any leaked token.

### 2. Make ECHO work under lab restrictions

**Current blockers.** The workspace has no Dockerfile or `.dockerignore`. [Flask](app/app.py) binds to `127.0.0.1` and loads the recognizer before serving. [Storage paths](src/echo/paths.py) default to a Windows directory and share one root for inputs, checkpoints and diary writes. A successful laptop demo cannot verify this setup in Docker.

- [ ] Build a Linux `amd64` image targeting under approximately 5 GB. Use a slim base, a multi-stage build and an explicit file allowlist. Exclude Git history, credentials, consent records, private clips, transcripts, personal diaries and study logs. Bundle permitted runtime dependencies, audio tools, model weights, tokenizer and the selected adapter in a readable location such as `/app/models`. Resolve Linux paths without relying on the laptop cache, Windows adapter paths or runtime downloads.
- [ ] Start with `docker run <image>` and no arguments as a non-root user. Avoid terminal prompts, TTY requirements, browser launches and URLs the grader must edit. Keep the service running on **`0.0.0.0:5000` inside the container**. Publish only on host loopback for testing. Verify HTTP **200** at `/` within **120 seconds** from cold start. Ensure a fresh grader can use the app without a login or provide working demo-only credentials on the form.
- [ ] Read supplied input only from read-only `/data`. Handle an empty mount gracefully. Write persistent outputs, including saved diary entries, under `/out`. Create children there without changing the mount’s owner or permissions or assuming it is empty. Verify actual files after saving. Keep all other writes under `/tmp` or `/out` with a read-only root filesystem.
- [ ] Redirect `HOME`, `HF_HOME`, `MPLCONFIGDIR`, `XDG_CACHE_HOME`, `TORCH_HOME` and `NUMBA_CACHE_DIR` to writable scratch paths. Load bundled assets independently of these caches. Runtime `/tmp` starts empty and is capped at 2 GB. Anything copied there during the build will be hidden.

### 3. Build and test before pushing

Use Bash on Linux or WSL from the prepared build directory. Set `OWNER` to the lowercase GitHub username and `GROUP` to the verified Moodle code. The entire reference must be lowercase and the tag must be exactly `:submission`. Use dedicated test directories with no private data.

```bash
IMAGE="ghcr.io/${OWNER:?set OWNER}/proj-${GROUP:?set GROUP}"
TAG="$IMAGE:submission"
docker build --platform linux/amd64 -t "$TAG" .
mkdir -p sample_data sample_out
chmod 777 sample_out
REF="$TAG"
```

- [ ] Verify the build, architecture, image size and non-root user. Run this **same web test** before upload and again by registry digest. Start with empty `sample_data`, then test any supported grader inputs using safe samples. Check each command before proceeding.

```bash
docker run --rm -d --name webtest -p 127.0.0.1:5000:5000 \
  --read-only --tmpfs /tmp:rw,size=2g,exec,mode=1777 \
  --cap-drop ALL --security-opt no-new-privileges \
  --memory 8g --cpus 4 \
  -v "$PWD/sample_data:/data:ro" -v "$PWD/sample_out:/out:rw" "$REF"
sleep 10
curl -fsS -o /dev/null -w 'health: %{http_code}\n' http://127.0.0.1:5000/
docker logs webtest
```

- [ ] If still starting at 10 seconds, repeat the health check within the original 120-second limit. Record the first HTTP 200 time. Open the published URL in a fresh browser session. Verify recording, transcription, correction, save, refresh and replay. Inspect `sample_out` and logs for missing assets, failed writes or crashes. Record actual inference time and output paths. Remove only this test container with `docker rm -f webtest` after inspection. Repeat with a fresh output directory to rule out cached state.

### 4. Push privately, grant access and retest the registry copy

- [ ] Confirm the destination is the owner’s private GHCR package. Run `docker push "$TAG"` and record the full **`sha256:` digest from the push**. If buildx produces attestations instead of a plain image, rebuild with `--provenance=false --sbom=false`, retest and push again. Use the final digest everywhere.
- [ ] Open GitHub profile → Packages → `proj-<group>` → Package settings. Verify **Private**. Never switch to public. Under Manage access, invite the confirmed teaching account with **Read**. For inherited access, disable inheritance and grant package-level Read, or verify the approved linked-repository Read arrangement. Reload and confirm the evaluator’s access. **An inaccessible private package counts as a non-submission.**
- [ ] Remove only the local submission tag with `docker image rm "$TAG"`. Set `DIGEST` to the full pushed value including `sha256:`. Run `REF="$IMAGE@${DIGEST:?set DIGEST}"` and `docker pull "$REF"`. Repeat the entire web test above with this digest reference. Do not reset `REF` to the tag. Record the passing digest, timings and output evidence. Any replacement push before cutoff requires a fresh digest, retest and metadata update.

### 5. Submit both assignment files after Docker verification

- [ ] Create a separate **PDF or Markdown metadata file** using the exact section 10 table. Submit the completed form as instructed. Fill every row, using `n/a` only where inapplicable. The project report, paper, rehearsal guide and ZIP cannot replace this file.
- [ ] Include group number, every member’s name and ID, project title, owner’s GitHub username, full tagged image name, separate verified digest, kind, port, health path, login details or `none`, GPU requirement and reason, measured startup and action timings, `batch-net` justification (`n/a` for web), actual training hardware and wall time, and the course-required AI assistance disclosure. Accurately describe assistance with code, analysis and presentation materials.
- [ ] Include one paragraph on what to inspect and exactly what lands in `/out`. Give **three or four** concrete TA actions with the final button labels and expected results. Reproduce each action against the pulled image before writing it down. Remove all examples and placeholders.
- [ ] Attach **both** the completed metadata **PDF or MD** and [ECHO-Presentation.pptx](deliverables/ECHO-Presentation.pptx) to **this assignment**. Open both uploaded files, check the digest against the final push, finalize the submission before cutoff and retain the submission confirmation. A saved draft or a GHCR upload alone is incomplete.
- [ ] **Keep the image and evaluator access intact until marks are published.** After the deadline, deleting, retagging or changing visibility counts as a non-submission. The graders record the cutoff digest and will ignore later pushes.

## Defense plan

The instructor sets separate limits of **5 minutes for slides, 5 for the demo and 10 for discussion**. Overruns cost marks. Reset the timer for each section. All four team members must speak. The team had no formal mentor.

| Slide clock | Speaker | Slides and handoff |
|---|---|---|
| 0:00–1:00 | Ammar Ahmed | 1–2 · Student diary, Arabic code-switching and the controlled comparison on an 8 GB GPU |
| 1:00–1:45 | Youssef Mahmoud | 3 · Why the team moved to Egyptian broadcast speech and split by programme |
| 1:45–2:35 | Mariam Zakary | 4 · Whisper, LoRA, QLoRA and validation-based selection |
| 2:35–4:30 | Mostafa Magdy | 5–6 · Baselines, error rates, usability limits and transition to the demo |

The 494-word script targets 4:30. This is an estimate. If slide 5 starts after 3:00, use the short ending on page 2 of the guide.

**Demo target 4:20.** Ammar records a fresh 8–12 second Egyptian Arabic entry. Youssef replays and corrects it. Mariam saves it and shows the edit survives a Journal refresh. Mostafa compares a validation sample with its reference and two drafts at [Hear the difference](http://127.0.0.1:5000/about#listen). Ammar deletes only the new example. Mostafa closes by distinguishing the live demonstration from the broadcast benchmark.

Use an isolated demo diary. Before the session, check the microphone, speakers, local C-T model and one warm-up transcription. Prepare a labelled rehearsal entry and open the validation comparison in a second tab. If transcription stalls for 15 seconds, disclose the failure and switch to the prepared evidence. Rehearse three times, including one run with the fallback.

## Results to defend

- **Primary comparison.** On 12 held-out MGB-3 programmes, Whisper Small (A) scored 74.73% strict word error rate and Small LoRA (C) scored 43.18%. The 31.55-point reduction was 42.22% relative. C improved on 11 of 12 programmes. The paired 95% bootstrap interval for the reduction was 22.19–42.47 points. These results measure broadcast speech. Spontaneous diary accuracy remains unknown. See the [frozen evaluation](results/tables/final_evaluation.json).
- **Follow-up.** B duplicated A’s weights. The replacement Egyptian fine-tune B2 scored 55.93%. Turbo went from 45.95% to 30.53% with LoRA. The team chose C-T for the app after seeing test scores. The [addendum](results/tables/addendum_evaluation.json) reused the same test programmes. No completed round 3 result is included.
- **Usability.** Two testers corrected 20 blinded A/C drafts across ten paired validation clips. Pooled correction time fell 4.54%, but the testers moved in opposite directions. Neither completed deletion unaided. The [study](results/tables/usability_evaluation.json) cannot establish a general speed benefit or quantify C-T usability.
- **Vocal style.** The app classifier scored 0.318 Egyptian macro-F1. The experimental variant using the other Egyptian speaker reached 0.508, below the 0.55 target. The [evaluation](results/tables/emotion_evaluation.json) covers two acted voices. It cannot establish how a diary user feels.

## Notebook and repository state

All eight notebooks were revised. Follow the [run order](docs/run_order.md) with the existing freezes and tables intact. Missing archives can trigger training or inference.

- **00–02** cover corpus, scoring and pilot checks. Keep `RUN_PILOT_INFERENCE = False` for review.
- **03, 04 and 07** separate the ten original runs from the seven follow-up runs, exclude round 3, check archived evaluations and handle missing private diagnostics. Leave `SHOW_TRANSCRIPTS = False`. Existing cost plots on disk predate the plotting fixes.
- **05** defaults to reading archived results. Leave preparation, selection, freeze and test switches off. The historical vocal-style run used a modified working tree. Missing annotation timing and independent review evidence cannot be reconstructed from the saved results.
- **06** reuses the study plan and checks anonymous aggregates. Leave `CREATE_NEW_PLAN = False`. Study event logging now requires a matching consented task session. Facilitator ticks determine unaided completion.

The working tree contains pre-existing edits, deletions and untracked files alongside the notebook fixes. Review `git status --short` before staging anything. Preserve the working tree and frozen evidence. No commit or push was made for this handoff. Keep private audio, transcripts, consent records, predictions and checkpoints under `C:\ECHO_DATA` and out of shared files.

## Verification still due

Completed checks covered notebook structure, compilation of 68 code cells, Python and study JavaScript syntax, rendered document and slide inspection, six sets of speaker notes and the eight-file archive. Static checks do not establish clean-kernel stability. The project test suite, corpus check, live app and timed team rehearsals remain outstanding.

From `C:\ECHO` with the project environment active, run each command separately. Stop and investigate any failure before continuing.

| Command | Expected outcome |
|---|---|
| `python -m pytest -q` | All collected tests pass. |
| `python scripts/04_check_corpus.py` | Prints `Corpus is consistent.` with the private corpus available. |
| `python -m notebook` | Opens Jupyter. Review 00, 01, 02, 03, 04, 07, 05 and 06 in fresh kernels using the archived settings above. Check for exceptions, missing inputs and unexpected recomputation. Clear private outputs before sharing. |
| `python app/app.py` | Serves [the local diary](http://127.0.0.1:5000/) with cached C-T assets. Verify a recording, correction, save, refresh, replay and deletion in the demo diary. |
