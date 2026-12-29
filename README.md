# Storytelling Microduck

**Do a robot's gestures help people pay attention to a story and remember it?**

A human–robot interaction study with a simulated
[Microduck](https://github.com/pollen-robotics/microduck_rl) robot in
[MuJoCo](https://mujoco.org). Two robots, **Pıtır** (orange) and **Bulut** (teal), tell
short Turkish stories. Each participant watches one story with gestures and one story with a
robot that stands still. We then compare how much they remember, how often they face the
screen, and how they rate the robot.

*AID 466 course project, Group 18, Hacettepe University, December 2026.*

<p align="center">
  <img src="docs/media/story_A_side_by_side.gif" alt="Story A, picnic scene: on the left Pıtır and Bulut dance (gesture condition); on the right the same frame with both robots standing still (static condition)" width="100%">
</p>

The two videos above play the same sound, scene and camera, frame by frame. The only
difference is that in the gesture condition the robots move and their beaks move with the speech.

---

## Contents

- [Results](#results)
- [How the robot videos are made](#how-the-robot-videos-are-made)
- [The study](#the-study)
- [Measuring attention](#measuring-attention)
- [Repository layout](#repository-layout)
- [Running the code](#running-the-code)
- [Privacy](#privacy)
- [Credits](#credits)

---

## Results

24 participants, within-subjects (each person saw both conditions). Comparisons are paired and
two-sided, α = 0.05: paired t-test when the differences are normal (Shapiro–Wilk), otherwise
Wilcoxon. H1a and H1b are tested at question level with a logistic mixed model
(correct ~ condition × question group + story + order + (1|participant) + (1|question)).
H1 is the single confirmatory test; the six secondary tests are corrected with Holm–Bonferroni.
Only aggregate values are shown. Values are mean (SD).

| Measure | Static | Gesture | Difference [95% CI] / OR | dz | p | Holm p |
|---|---|---|---|---|---|---|
| **H1** total recall (0–12) | 9.67 (2.08) | 10.46 (1.32) | +0.79 [−0.03, 1.62] | 0.40 | .066 | – |
| H1a gesture-linked questions (0–5) | 4.08 (1.02) | 4.58 (0.72) | OR 3.20 [1.26, 8.08] | – | .014 | .056 |
| H1b other questions (0–5) | 4.04 (1.12) | 4.17 (0.82) | OR 1.26 [0.56, 2.86] | – | .581 | .581 |
| H2a screen-facing, whole story (n = 23) | 77.7 % | 86.4 % | +8.7 pts [0.8, 16.6] | 0.47 | .033 | .098 |
| H2b screen-facing in gesture windows (n = 23) | 78.0 % | 86.8 % | +8.8 pts [0.8, 16.8] | 0.48 | .033 | .098 |
| **H3** animacy (1–5) | 2.38 (0.97) | 3.03 (0.76) | +0.65 [0.23, 1.07] | 0.65 | .004 | **.024** |
| **H3** likeability (1–5) | 3.26 (0.60) | 3.74 (0.70) | +0.48 [0.15, 0.82] | 0.62 | .006 | **.031** |
| Manipulation check: "how much did the robot move?" (1–5) | 2.04 | 3.75 | +1.71 [1.02, 2.40] | 1.05 | < .001 | – |

H1 uses Wilcoxon, H1a/H1b the logistic mixed model (OR = odds of a correct answer in the gesture
condition), the others paired t-tests.

**In short:**
- Every measure moved in the expected direction.
- After correction, only **animacy** and **likeability** are significant: with gestures, the
  robot was seen as more alive and more likeable.
- Recall (H1) was higher with gestures, but not significantly (p = .066). Gesture-linked questions
  had about three times higher odds of a correct answer (OR 3.20), but this is not significant after
  correction (Holm p = .056). Recall of information told without gestures did **not** drop, so there
  is no sign that the gestures distracted from the story.
- Possible reasons for the weak recall effect: a ceiling effect (about 10 of 12 correct), a small
  sample, and noise in the attention measure.
- 18 of 24 participants preferred the gesture video, 2 preferred the static one and 4 had no preference.
- A smile score was computed for every frame, but it showed no significant difference between the
  conditions (p = .21), so it was not used in the analysis.

---

## How the robot videos are made

All stimuli are **pre-rendered videos**, so every participant sees exactly the same robot.
Nothing is controlled live during the study.

```
story text ──► edge-tts ──► audio + time of every word
                                   │
plan JSON (trigger word ──► gesture) ┘
                                   ▼
           gesture library ──► commands to pre-trained policies (50 Hz)
                                   ▼
                    MuJoCo 3.10.0 physics (5 ms step) ──► 30 fps frames
                                   ▼
                        FFmpeg adds the audio ──► MP4
```

- **Robot and simulator.** Microduck is a small open-source biped from Pollen Robotics. We use
  its MuJoCo model and its **pre-trained motion policies** (small neural networks, run with
  ONNX Runtime on a CPU). We did not train anything.
- **Speech.** [edge-tts](https://github.com/rany2/edge-tts) (voice `tr-TR-EmelNeural`, +35 % rate)
  reads the story and returns the time of every word.
- **Word–gesture alignment.** In the plan file, each gesture is linked to a trigger phrase.
  The gesture starts 0.3 s before that phrase is spoken.
- **Gesture library.** Our own gestures (walk, spin, sit and eat, kick, dance, nod, wave, look
  around…) are timed sequences of commands to the policies: body speed, turning, head angles and
  body pose. Sitting and kicking use their own policies.
- **Beak.** The model has no beak joint. Right before each frame is drawn, we rotate the lower
  beak in the image. It opens once per syllable, using the word times. It is only a visual effect
  and does not affect the physics.
- **Static condition.** Same audio, scenes and camera. Both robots stand still, the beak stays
  closed and the ball does not roll.

<p align="center">
  <img src="docs/media/gesture_library.gif" alt="Four gestures from the gesture library in a 2×2 grid: Pıtır walks, spins, sits down and kicks a ball" width="70%">
</p>

### Two stories, six scenes

Each story has three scenes. The scene changes with a short fade when a trigger word is spoken.
Both stories contain the same 22 gestures for Pıtır and 7 for Bulut, each one inside a different event.

<p align="center">
  <img src="docs/media/scenes.jpg" alt="Six scenes: A1 home by the lake, A2 big tree, A3 picnic, B1 forest clearing, B2 Bulut's house, B3 campfire" width="100%">
</p>

<p align="center">
  <img src="docs/media/story_B_side_by_side.gif" alt="Story B in front of Bulut's house: on the left Pıtır kicks the ball to Bulut (gesture condition); on the right both robots stand still (static condition)" width="100%">
</p>

**Why no ROS?** ROS is useful when a robot is controlled live. Here the robot is not controlled
live, and Microduck's own software already uses MuJoCo and ONNX. The only live link in the study
is the screen app telling the camera program when each video starts and ends. A local HTTP
message is enough for that.

---

## The study

- **Design:** within-subjects. Each participant watches one story with gestures and one story
  that is static. Story and order are counterbalanced over four groups:

  | Group | First video | Second video |
  |---|---|---|
  | G1 | A static | B gesture |
  | G2 | A gesture | B static |
  | G3 | B static | A gesture |
  | G4 | B gesture | A static |

- **Session flow:** consent → demographics → calibration video → story 1 → 20 s count-down
  (filler task) → 13 recall questions → mental effort and interest → robot questionnaire
  (Godspeed animacy and likeability) → 1 min break → story 2 → same steps → closing questions → debrief.
- **Recall questions:** 3 about moments with a gesture, 5 about moments without one, 2 cause–effect
  questions (answered while Pıtır moves), 2 event-order questions and 1 main-idea question.

The whole session runs in a local web app (`screen/`). Participant answers and camera data are
saved on the experimenter's computer only.

---

## Measuring attention

A webcam and [MediaPipe](https://ai.google.dev/edge/mediapipe) face landmarks estimate, frame by
frame, whether the participant is **facing the screen**: the head points at the screen, the eyes are
open and the gaze is not off to the side. A short calibration video gives each person's neutral pose.

- **No images or video are stored.** Only numbers are written to disk (head angles, gaze, eye
  closure, a smile score).
- The screen app sends `playback_start` / `playback_end` events to the camera program, so each frame
  can be matched to the exact second of the story and to the gesture windows (−1 s to +3 s around each gesture).

`perception/demo.py` contains two presentation demos that were **not** used in the study: a live view of
the screen-facing estimate, and a closed-loop version where the story pauses and the robot calls the
viewer back when they look away.

---

## Repository layout

```
simulation/   video generation: MuJoCo world, gesture library, plans, TTS, beak, rendering
  stories/    story texts, plan files, word timings, questions
  out/        final stimuli: A/B × moving/static videos, gesture and beak timelines
screen/       local web app for the study (participant session + experimenter view)
perception/   webcam logger (MediaPipe), validation test, presentation demos
analysis/     attention analysis, statistics and figures
stimuli/      gesture timelines used by the analysis
tests/        unit tests
docs/media/   images for this README
ANKET.md      questionnaire and session flow (Turkish)
rapor.md      report notes, decisions and results (Turkish)
```

---

## Running the code

Python 3.10–3.12.

```bash
git clone https://github.com/ebrarkuz/hri-storyteller-microduck.git
cd hri-storyteller-microduck
./setup.sh                      # creates .venv and installs requirements.txt
source .venv/bin/activate       # Windows: .venv\Scripts\activate
```

| Command | What it does |
|---|---|
| `python -m screen.server --open` | Starts the study app at `http://127.0.0.1:8780` (local only). It also starts and stops the camera logger. |
| `python -m perception.logger --participant TEST --preview` | Tries the camera with a preview window. Quit with `q`. |
| `python -m perception.validate --person NAME` | Checks the screen-facing measure (about 1.5 min). |
| `python -m analysis.fake_data` | Creates fake data for testing the analysis. |
| `python -m analysis.attention --data data/fake --timelines data/fake --out results/fake` | Runs the analysis on the fake data. |
| `python -m analysis.recall_models` | H1 check with story and order (mixed model), from the anonymised table. |
| `python -m analysis.anon_table` | Rebuilds the anonymised table (needs the private `data/`). |
| `python -m pytest` | Runs the tests. |

The finished stimuli are already in `simulation/out/`. To render them again you need the
[microduck_rl](https://github.com/pollen-robotics/microduck_rl) repository. See
[`simulation/README.md`](simulation/README.md) (Turkish).

More detail, in Turkish: [`screen/README.md`](screen/README.md) (study app) and
[`simulation/README.md`](simulation/README.md) (videos).

---

## Privacy

Participant data (answers, camera numbers, session logs) is **not in this repository**. It stays
on the university drive. `data/` and `results/` are in `.gitignore`. Only aggregate results are
published, in the final report and above, plus one anonymised score table:
[`results/anon_scores.csv`](results/anon_scores.csv). It has one row per participant code
(P01–P24) and story, with the counterbalancing group, recall scores, Godspeed means, the other
questionnaire scores and the screen-facing measures. It has no demographics, timestamps,
free-text answers or camera data. P03's attention columns are empty (face visible in less than
80 % of a video).

---

## Credits

- **Team (Group 18):** Zümral Yılmaz (introduction, study design, study app), Ebrar Kuz
  (simulation, robot implementation, demo video), Musab (attention measure, pilot study, analysis).
- [Pollen Robotics – microduck_rl](https://github.com/pollen-robotics/microduck_rl): robot model and
  pre-trained policies.
- [MuJoCo](https://mujoco.org): E. Todorov, T. Erez and Y. Tassa, "MuJoCo: A physics engine for
  model-based control", IROS 2012.
- [MediaPipe](https://ai.google.dev/edge/mediapipe) face landmarks, [edge-tts](https://github.com/rany2/edge-tts),
  [FFmpeg](https://ffmpeg.org).
