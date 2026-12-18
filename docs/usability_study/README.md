# Usability study: session kit

The formative usability study of proposal section 5.1, analysed in notebook 06. Two testers (U1 and U2) each spend about 30 minutes with the app on this laptop, one at a time. The plan was made for four testers in two pairs; the study ends after the first pair (decision 2026-12-11). U1 and U2 correct the same 10 clips, each drafted once by A and once by C, so the pair is balanced on its own.

Testers are consenting students who speak Egyptian Arabic and type Arabic comfortably. They must not have transcribed any ECHO clip, and they are not the people who recorded diary or vocal-style audio.

## Reviewing the completed study

The first pair completed 20 corrections. Leave `CREATE_NEW_PLAN = False` in notebook 06 to inspect the saved plan and compare the results with `results/tables/usability_evaluation.json`. Draft-to-final edits measure correction burden. Only facilitator ticks count as unaided task completion.

## Before the first session of a new study

1. In a fresh study directory, set `CREATE_NEW_PLAN = True` in notebook 06 and run setup and section 2 once. It writes `ECHO_DATA/study/plan.json`, which gives each tester 10 validation clips, half drafted by A and half by C, in alternating order and with the system hidden. The plan is never regenerated.
2. Print two copies of the consent form below.

## Each session

Everything happens on one page, `http://127.0.0.1:5057/study`, in English or Arabic.

1. Start the app in a terminal and leave it running, unless it already is:

   ```powershell
   python app/app.py --port 5057
   ```

   This runs C-T, the app's default model. Both testers use it for the diary tasks. The drafts in the correction task are saved A and C transcripts, so the running model does not affect them.

2. Open `/study` and press **Start** next to the tester's code (U1, then U2). Hand the laptop to the tester.
3. **Consent.** The tester reads the consent text, types their name and ticks the box. The name is saved only in `ECHO_DATA/consent/study_key.csv`, never with the results. The printed form below is a backup for a signed paper copy; keep any scan or photo in `C:\ECHO_DATA\consent\`, never in the repository.
4. **Correction task.** The tester corrects 10 clips. Do not help with the text and do not say which system wrote a draft. Tell them:
   - "Listen to each clip and fix the text so it matches exactly what is said. Replay as often as you like. Press Done when the text is right."
   - Spelling: write words as they are said in Egyptian Arabic; English words in Latin letters.
5. **Diary tasks.** The page lists the four tasks and opens the diary in a new tab. The tester makes a diary named with their code (no PIN), records a short entry, fixes and saves it, then opens Journal, replays it, edits it and deletes it.
6. **Your part.** In the box at the bottom of step 3, tick each task the tester finished without help and write anything that confused them or went wrong. The page shows which diary actions it saw since the step began, as a check. Press **Save and finish**. Afterwards delete the empty diary in Settings.

A session that stops halfway carries on from the same point when you press **Continue** next to the code. After U2's session the page shows the first results; run notebook 06 for the full analysis.

---

## Consent form

**ECHO: Egyptian Arabic voice diary (DSAI 456 course project). Usability test**

**What you will do.** You will listen to 10 short Arabic audio clips from public broadcasts and correct the text that a speech-recognition system wrote for each one. Then you will record one short diary entry of your own, edit, save, replay and delete it. It takes about 30 minutes.

**What is recorded.** For each clip, the time you spent correcting it, how often you replayed it and your corrected text. For the diary tasks, only which actions you completed. Your own diary recording is deleted during the test (the delete task), and its text is never logged. You are identified only by a code (U1 to U4); your name is not stored with the results.

**Use.** The results are used only for this course project's report and presentation, as group averages and short anonymous observations. Nothing leaves this laptop.

**Your choice.** Taking part is voluntary. You may stop at any time without giving a reason, and you may ask for your results to be removed.

I have read this form and agree to take part.

Name: ______________________  Signature: ______________________  Date: __________  Code: U___

---

## استمارة موافقة

**ECHO: يوميات صوتية باللهجة المصرية (مشروع مقرر DSAI 456). اختبار سهولة الاستخدام**

**ما الذي ستفعله.** ستستمع إلى 10 مقاطع صوتية قصيرة باللغة العربية من برامج إذاعية وتلفزيونية عامة، وتصحح النص الذي كتبه نظام التعرف على الكلام لكل مقطع. بعد ذلك ستسجل يومية قصيرة بصوتك، ثم تعدّلها وتحفظها وتعيد تشغيلها وتحذفها. يستغرق ذلك نحو 30 دقيقة.

**ما الذي يُسجَّل.** لكل مقطع: الوقت الذي قضيته في التصحيح، وعدد مرات إعادة التشغيل، والنص بعد تصحيحك. وفي مهام اليوميات: المهام التي أنجزتها فقط. يُحذف تسجيلك الشخصي أثناء الاختبار نفسه (مهمة الحذف)، ولا يُحفظ نصه أبدًا. يُشار إليك برمز فقط (U1 إلى U4)، ولا يُحفظ اسمك مع النتائج.

**الاستخدام.** تُستخدم النتائج فقط في تقرير هذا المشروع وعرضه، في صورة متوسطات للمجموعة وملاحظات قصيرة دون أسماء. لا يخرج شيء من هذا الجهاز.

**حرية الاختيار.** المشاركة تطوعية. يمكنك التوقف في أي وقت دون ذكر السبب، ويمكنك أن تطلب حذف نتائجك.

قرأت هذه الاستمارة وأوافق على المشاركة.

الاسم: ______________________  التوقيع: ______________________  التاريخ: __________  الرمز: U___
