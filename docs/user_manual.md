# User Manual: EEG-AAC Input System

This manual is intended for a carer or technically capable person responsible for setting up the EEG-AAC input system before use. It covers hardware and software prerequisites, the setup procedure, signal verification, parameter adjustment, and basic troubleshooting. The system should not require any interaction from the user once it is running.

## Contents

1. [Prerequisites](#1-prerequisites)
2. [Setup procedure](#2-setup-procedure)
3. [Adjusting detection parameters](#3-adjusting-detection-parameters)
4. [Troubleshooting](#4-troubleshooting)
5. [Ending a session](#5-ending-a-session)

---

## 1. Prerequisites

Before setting up the system for the first time, ensure the following hardware and software requirements are met.

### Hardware required

- Muse 2 EEG headset (charged and powered off until setup begins)
- A PC or laptop running Windows 10 or later with Bluetooth enabled
- Tobii Dynavox I-13 running TD Snap, configured in switch access mode (see [section 2.1](#21-one-time-configure-td-snap-for-switch-access))

### Software required

The following software must be installed on the PC before use:

| Software | Purpose | Install command |
|---|---|---|
| Python 3.8+ | Runtime environment | [python.org](https://www.python.org/) |
| MuseLSL | Streams Muse 2 data over LSL | `pip install muselsl` |
| pylsl | Receives the LSL stream in Python | `pip install pylsl` |
| NumPy | Signal processing | `pip install numpy` |
| pyautogui | Simulates keypress output | `pip install pyautogui` |

The packages needed for the blink detector can be installed in one command:

```
pip install muselsl pylsl numpy pyautogui
```

Alternatively, install everything (including the extra packages used by the P300 experiment script) from the repository's requirements file:

```
pip install -r requirements.txt
```

> **Note:** `scipy` and `pygame` are only needed for the experimental P300 oddball script, not for the blink detector itself.

---

## 2. Setup procedure

Follow these steps in order each time the system is used. Sections 2.1 and 2.2 only need to be completed once. Sections 2.3 to 2.5 are repeated every session.

### 2.1 One time: configure TD Snap for switch access

By default TD Snap uses dwell selection. This must be changed once to switch access mode:

1. On the Dynavox, open TD Snap settings.
2. Navigate to **Access → Access Method**.
3. Select **Switch Access**.
4. Set the switch input to **Spacebar**.
5. Save and exit.

The Dynavox will now use spacebar presses as selection triggers rather than dwell timers. Eye tracking is still used for navigation and will hold a circle on whatever symbol is being gazed upon.

### 2.2 One time: create an eye tracking profile for the user

If the user does not already have an eye tracking profile on the Dynavox:

1. Open **Eye Gaze** settings on the Dynavox.
2. Select **New Profile**, save the profile under the user's name, and follow the calibration procedure.
3. The user will be asked to track a dot across several positions on the screen.

### 2.3 Each session: power on the Muse 2 and establish the LSL stream

1. Power on the Muse 2 by pressing the button on the device.
2. On the PC, open a terminal or command prompt.
3. Run the following command to begin streaming:

   ```
   muselsl stream
   ```

4. Wait until the terminal confirms a connection to the Muse 2. This usually takes about 10 seconds.

### 2.4 Each session: fit the headset and verify signal quality

Correct headset placement is critical. Poor electrode contact is the most common cause of false triggers and missed detections.

1. Place the Muse 2 on the user's head with the forehead sensors (AF7, AF8) positioned flat against the skin above the eyebrows.
2. Ensure the ear sensors (TP9, TP10) are seated behind the ears with firm contact against the skin. For users with thick or long hair, gently part the hair at the sensor positions to ensure direct skin contact.
3. In a second terminal window, run:

   ```
   muselsl view
   ```

4. A live signal display will open. All four channels should show a smooth, low-noise waveform. A channel showing erratic, high-amplitude noise indicates poor electrode contact. Readjust the headset at that sensor position and check again before proceeding.

### 2.5 Each session: launch the detection script

1. Ensure the `muselsl stream` process from section 2.3 is still running.
2. In a new terminal window, navigate to the project directory and run:

   ```
   python src/read_muse2.py
   ```

3. Test detection by blinking deliberately. The terminal should print a detection message and the Dynavox should register a selection. If this does not happen, refer to [section 4](#4-troubleshooting).

---

## 3. Adjusting detection parameters

The detection threshold and cooldown period can be adjusted if the default settings are not working well for a particular user. Open `src/blink_detector.py` in any text editor.

**Blink threshold** is set in the `if __name__ == "__main__":` block at the bottom of the file:

```python
detector = MuseGestureDetector(
    window_size=250,
    blink_threshold=-100,
    eyebrow_threshold=80
)
```

**Cooldown** is set in the `__init__` method of the `MuseGestureDetector` class:

```python
self.cooldown = 0.3
```

| Parameter | Default | Making it larger / stronger | Making it smaller / weaker |
|---|---|---|---|
| `blink_threshold` (µV, negative value) | `-100` | Move further from zero (e.g. `-150`): fewer triggers, needs a stronger blink | Move closer to zero (e.g. `-70`): more triggers, higher false-positive risk |
| `cooldown` (seconds) | `0.3` | Longer gap required between selections | Faster repeated selections possible |

> **Tip:** Change one parameter at a time and re-test with deliberate blinks after each change.

---

## 4. Troubleshooting

| Problem | Likely cause | Solution |
|---|---|---|
| No stream found on launch | MuseLSL not running, or Muse 2 not connected | Ensure `muselsl stream` is running and the Muse 2 LED is active |
| Frequent false triggers | Poor electrode contact, or threshold too sensitive | Readjust the headset, check the signal via `muselsl view`, and make `blink_threshold` more negative (e.g. `-150`) |
| No detection when blinking | Threshold too strict, or poor TP9/TP10 contact | Check temporal sensor contact, and move `blink_threshold` closer to zero (e.g. `-70`) |
| System stops responding mid-session | Bluetooth disconnection | Restart `muselsl stream` and relaunch the detection script |
| Dynavox not responding to detections | TD Snap not in switch access mode, or Dynavox window not in focus | Verify the switch access configuration ([section 2.1](#21-one-time-configure-td-snap-for-switch-access)) and ensure the Dynavox window is active |

---

## 5. Ending a session

To stop the system, press `Ctrl+C` in the detection script terminal window. The MuseLSL stream can be left running or stopped with `Ctrl+C` in its own terminal. The Muse 2 will power off automatically after a period of inactivity, or can be powered off manually by holding the button until the LED turns off.
