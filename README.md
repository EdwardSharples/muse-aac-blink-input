# Muse AAC Blink Input

Blink-based switch input for AAC (augmentative and alternative communication) devices, using a consumer Muse 2 EEG headset. It detects deliberate blinks in real time and uses them to confirm selections in Tobii Dynavox TD Snap, as an alternative to dwell selection.

![Demo: blink detection script running and muselsl view](media/demo.gif)

![Demo: blink selection in TD Snap](media/demo2.gif)

## The idea

Eye-gaze AAC devices like the Tobii Dynavox I-13 usually confirm a selection with a dwell: you hold your gaze on a symbol for around 1.2 seconds. That works, but it can be slow and tiring, especially for people whose gaze control is itself unreliable.

This project keeps eye gaze for **navigation** and moves **selection** to a blink. A Muse 2 headset detects a blink using the EEG signal, and then the spacebar is pressed automatically. TD Snap is set in switch access mode, so the spacebar acts as the "select" key.

It works as an input enhancement layer for existing AAC systems, rather than a replacement for them. Because the output is just a keypress, it should work with any AAC software that supports switch access.

> This started as my BSc Computer Science dissertation at the University of Nottingham: *Consumer neurotechnology for accessible communication*.

## How it works

![System architecture](media/architecture.png)

1. **Stream:** [MuseLSL](https://github.com/alexandrebarachant/muse-lsl) streams the Muse 2's four EEG channels (TP9, AF7, AF8, TP10) over Bluetooth via the Lab Streaming Layer.
2. **Buffer:** each channel is stored in a rolling buffer of 250 samples (about one second at 256 Hz).
3. **Baseline:** the median of each buffer acts as a moving baseline. The median is used rather than the mean because a blink spike would otherwise skew the baseline and reduce sensitivity. No calibration step is needed, and the baseline adapts to drift.
4. **Detect:** a blink is registered when the minimum of the latest 50 samples falls at least 100 µV below the baseline on **both** TP9 and TP10 at the same time. Requiring both channels reduces false triggers from a single noisy electrode.
5. **Cooldown:** after a detection, a 0.3 second cooldown stops one physical blink from firing several selections.
6. **Output:** [pyautogui](https://pyautogui.readthedocs.io/) presses the spacebar, and TD Snap handles the rest.

The thresholds and cooldown are easy to adjust per user. See the [user manual](docs/user_manual.md).

## Results

Evaluation was informal: self-testing, plus one observation session with a participant already familiar with the Dynavox.

**Detection accuracy** (100 deliberate blinks per condition, self-tested)

| Electrode contact | Accuracy |
|---|---|
| Good contact, no hair interference | 100% |
| Degraded contact (simulating longer hair) | about 95% |

**Selection speed** (spelling tasks on the Dynavox, mean of 3 runs each)

| Task | Dwell | Blink | Reduction |
|---|---|---|---|
| "Hello" (5 letters) | 13.0 s | 4.7 s | 64% |
| Longer phrase (19 letters) | 102.0 s | 63.7 s | 38% |

Blink input was faster, but less accurate: dwell produced zero selection errors, while blink input had occasional misselections, mostly when a blink coincided with a gaze shift or when input was rushed.

**Please read these numbers with caution.** I tested the system on myself, which introduces developer bias, and the figures should be treated as upper-bound estimates. Ethical approval for testing with the intended user group (people with severe motor impairments such as spastic quadriplegia) was not obtained, so this has not been evaluated with them.

One useful finding from the participant session: blink speed varies between people, and a slow natural blink could cause the eye tracker to lose fixation before the selection registered. The participant also preferred raising their eyebrows over blinking. The detector already recognises eyebrow raises (bilateral positive deflection on AF7 and AF8) but doesn't yet use them to trigger a selection.

## Why blinks, and not "real" BCI paradigms?

I tried the standard approaches first, and none were reliable enough on the Muse 2 for real-time use:

- **P300** (visual oddball): weak deflections only. The Muse has no electrodes at the posterior midline where P300 is strongest. See `src/p300_muse.py`.
- **Motor imagery** (left vs right hand, LDA classifier): cross-validation accuracy was about 50%, which is chance level.
- **SSVEP:** set aside early. Staring at flickering stimuli duplicates what the eye tracker already does, and causes visual fatigue.

That pushed the project towards threshold detection of blink artefacts. They are normally filtered out as noise in EEG research, but here they are the signal: simple, needing no training, and often preserved in people with severe motor impairments.

## Getting started

**Requirements:** Windows 10 or later with Bluetooth, Python 3.8+, a Muse 2 headset, and an AAC device (or any application) set up to treat the spacebar as a selection switch.

```bash
# Install dependencies
pip install -r requirements.txt

# Terminal 1: stream the Muse 2
muselsl stream

# Terminal 2 (optional): check signal quality
muselsl view

# Terminal 3: run the detector
python src/read_muse2.py
```

Blink deliberately: the terminal should print a detection message and the spacebar press should register as a selection. For TD Snap configuration, headset fitting, parameter tuning and troubleshooting, see the full [user manual](docs/user_manual.md).

## Limitations

- **Setup takes several manual steps** and currently needs a carer or technically capable person. A single launcher would help.
- **Hair and electrode contact** at TP9/TP10 strongly affect reliability.
- **Bluetooth drops** make the system stop responding without an error message.
- **Involuntary blinks** can't be perfectly told apart from deliberate ones. This is the "contesting control" problem, and it matters most for communication tools, where unpredictability takes away control from the user.
- **No testing with the target user group**, and no measurement of fatigue over long sessions.

## Future work

- Eyebrow raise as an alternative selection trigger
- Per-user blink threshold tuning
- A unified launch tool that handles streaming, signal checks and the detector in one step
- Stream-loss detection with an alert
- A pause/disable control, so users and carers can switch detection off at any time
- Proper evaluation with the target user group, with ethical approval

## Repository layout

```
muse-aac-blink-input/
├── README.md
├── requirements.txt
├── LICENSE
├── src/
│   ├── read_muse2.py        # real-time blink detection and keypress output
│   └── p300_muse.py         # experimental P300 oddball paradigm
├── docs/
│   └── user_manual.md
└── media/                   # demo GIFs and figures
```

## Privacy

The system processes EEG data live and does not store any recordings. EEG data can be sensitive, so any future version that logs, transmits or stores data would need to consider UK GDPR requirements.

## Licence

Released under the [MIT Licence](LICENSE).

## Author

Edward Sharples, BSc Computer Science, University of Nottingham (2026).
