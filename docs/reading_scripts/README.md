# Reading scripts

Twenty diary-style scripts in Egyptian Arabic, `SC01.tsv` to `SC20.tsv`, for collecting **read speech** (speaker IDs `R##`). Read speech is training data only: it never enters validation or test, and a LoRA or QLoRA configuration uses it only when its `extra_sources` lists `"read"`.

Each script is one person's diary over a week or a month, about 56 lines of 10 to 30 words. Read aloud with a two-second pause after each line, one script takes about 8 to 10 minutes. The lines come in blocks with an intended mood (neutral, happy, sad, angry, the four styles in the proposal). Ten scripts have a male narrator and ten a female narrator; the header line says which.

| Script | Topic | Narrator |
|---|---|---|
| SC01 | A week at university | female |
| SC02 | First month in a new job | male |
| SC03 | A working mother of three | female |
| SC04 | Final year of secondary school | male |
| SC05 | Ramadan and Eid with the family | female |
| SC06 | Football and the gym | male |
| SC07 | A summer week in Alexandria | female |
| SC08 | Freelancing from home | male |
| SC09 | Engagement and wedding plans | female |
| SC10 | A week of illness and hospitals | male |
| SC11 | Learning to cook | female |
| SC12 | Moving to a new flat | male |
| SC13 | Preparing for job interviews | female |
| SC14 | Money, prices and the household budget | male |
| SC15 | Friends, a fight and making up | female |
| SC16 | A kitten that joined the family | male |
| SC17 | Volunteering at a charity | female |
| SC18 | Working abroad and coming home | male |
| SC19 | Studying online | female |
| SC20 | Winter rain and memories of the village | male |

## Spelling

The script text becomes the reference transcript, so it follows `docs/transcription_guide.md`: English words in Latin script with Arabic clitics as a separate word (`ال group`), only the listed loanwords in Arabic script (موبايل, مترو, أتوبيس, ...), numbers written as words, and no hesitation spellings. `tests/test_reading_scripts.py` checks every script for this, and for line length.

## Collecting a recording

1. The reader must not be one of the 24 diary corpus speakers, and signs the consent form first. Record who they are in the consent key, with their `R##` ID.
2. Give them the sheet for their script: run `python scripts/03e_make_reading_sheets.py` and open `sheets/SC##.html` on a phone or print it.
3. They record the whole script in one file, in order, with a two-second pause after each line. A mistaken line is not repeated; they note its number.
4. Cut and pre-fill: `python scripts/03d_cut_read_script.py <recording> SC## D#`. This makes one clip per line and fills the transcription sheet with the script text. Lines marked `CHECK` in the notes (wrong length or an unusual speaking rate) and any line the reader noted are listened to and their text corrected to what was actually said.
5. Register: `python scripts/03b_register_clips.py C:/ECHO_DATA/clips/D# R## --annotator script --environment read`, then `python scripts/04_check_corpus.py`.

A script may be read by several readers; each reader gets their own `R##` ID.
