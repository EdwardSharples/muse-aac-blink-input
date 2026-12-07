import pygame
import numpy as np
from pylsl import StreamInlet, resolve_byprop
import time
from collections import deque
from scipy import signal

# Configuration / Constants

WINDOW_SIZE = (800, 600)
SQUARE_SIZE = 200
STIMULUS_DURATION = 200
ISI = 1000
TOTAL_TRIALS = 100
TARGET_PROBABILITY = 0.2
EPOCH_START = -200
EPOCH_END = 800
LOWCUT = 0.5
HIGHCUT = 30.0
BLACK = (0, 0, 0)
BLUE = (59, 130, 246)
RED = (239, 68, 68)
WHITE = (255, 255, 255)

# EEG Stream Connection

print("Looking for EEG stream...")
streams = resolve_byprop('type', 'EEG', timeout=10)
if len(streams) == 0:
    raise RuntimeError("No EEG stream found. Make sure MuseLSL is running!")
inlet = StreamInlet(streams[0], max_buflen=360)
srate = inlet.info().nominal_srate()
print("Connected. Sampling rate: " + str(srate) + " Hz")

# Signal Processing

def apply_bandpass_filter(data, lowcut, highcut, fs):
    nyq = fs / 2.0
    b, a = signal.butter(4, [lowcut / nyq, highcut / nyq], btype='band')
    return signal.filtfilt(b, a, data)

# Data Buffers

eeg_buffer = deque(maxlen=int(srate * 2))
timestamp_buffer = deque(maxlen=int(srate * 2))
target_epochs = []
standard_epochs = []

# pygame Setup

pygame.init()
screen = pygame.display.set_mode(WINDOW_SIZE)
pygame.display.set_caption("P300 Oddball Paradigm")
clock = pygame.time.Clock()
main_font = pygame.font.Font(None, 36)
small_font = pygame.font.Font(None, 24)

# Drawing Functions

def draw_fixation():
    screen.fill(BLACK)
    cx, cy = WINDOW_SIZE[0] // 2, WINDOW_SIZE[1] // 2
    pygame.draw.line(screen, WHITE, (cx - 20, cy), (cx + 20, cy), 3)
    pygame.draw.line(screen, WHITE, (cx, cy - 20), (cx, cy + 20), 3)
    pygame.display.flip()

def draw_stimulus(is_target):
    screen.fill(BLACK)
    color = RED if is_target else BLUE
    cx, cy = WINDOW_SIZE[0] // 2, WINDOW_SIZE[1] // 2
    rect = pygame.Rect(cx - SQUARE_SIZE // 2, cy - SQUARE_SIZE // 2, SQUARE_SIZE, SQUARE_SIZE)
    pygame.draw.rect(screen, color, rect)
    pygame.display.flip()

def draw_instructions():
    screen.fill(BLACK)
    lines = [
        "P300 ODDBALL PARADIGM", "",
        "INSTRUCTIONS:",
        "- COUNT the RED squares silently",
        "- IGNORE the blue squares",
        "- Try not to blink during the flashes",
        "- Stay relaxed and focused", "",
        "Press SPACE to start",
        "Press ESC to quit"
    ]
    for i, line in enumerate(lines):
        font = main_font if i == 0 else small_font
        text = font.render(line, True, WHITE)
        screen.blit(text, text.get_rect(center=(WINDOW_SIZE[0] // 2, 100 + i * 40)))
    pygame.display.flip()

# EEG Collection and Epoch Extraction

def collect_eeg():
    while True:
        sample, timestamp = inlet.pull_sample(timeout=0.0)
        if sample is None:
            break
        eeg_buffer.append(sample)
        timestamp_buffer.append(timestamp)

def extract_epoch(stim_time, samples_before, samples_after):
    times = np.array(timestamp_buffer)
    if len(times) == 0:
        return None
    stim_idx = np.argmin(np.abs(times - stim_time)) # get EEG sample at the flash time
    start_idx = max(0, stim_idx - samples_before) # 51 samples back 
    end_idx = min(len(eeg_buffer), stim_idx + samples_after) # 204 samples forward
    epoch_data = np.array(list(eeg_buffer))[start_idx:end_idx] # cut the chunk out
    tp_avg = (epoch_data[:, 0] + epoch_data[:, 3]) / 2.0 # average tp9 and 10
    return apply_bandpass_filter(tp_avg, LOWCUT, HIGHCUT, srate) # remove muscle noise

# Results

def was_p300_detected(target_epochs, standard_epochs):
    # minus the standard average from target average to get P300
    difference = np.mean(target_epochs, axis=0) - np.mean(standard_epochs, axis=0)
    time_ms = np.linspace(EPOCH_START, EPOCH_END, len(difference))
    # check for peak in the 250-500ms window where P300 is supposed to show
    p300_window = (time_ms >= 250) & (time_ms <= 500)
    peak = np.max(difference[p300_window])
    if peak > 2.0:
        print("P300 detected! Peak: " + str(round(peak, 2)) + " uV")
    else:
        print("No P300 detected. Peak: " + str(round(peak, 2)) + " uV")

# Main Experiment Loop

def run_experiment():
    print("Total trials: " + str(TOTAL_TRIALS))
    print("Target probability: " + str(TARGET_PROBABILITY * 100) + "%")
    print("Press SPACE to start, ESC to quit...")

    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    waiting = False
                elif event.key == pygame.K_ESCAPE:
                    return False
        draw_instructions()
        clock.tick(60)

    # collect 2 seconds of EEG with just the cross
    start = time.time()
    while time.time() - start < 2.0:
        collect_eeg()
        draw_fixation()
        clock.tick(60)

    # turn ms into samples for window
    samples_before = int(abs(EPOCH_START) / 1000.0 * srate)
    samples_after = int(EPOCH_END / 1000.0 * srate)

    # run 100 trials
    for trial in range(TOTAL_TRIALS):
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return False

        # coin flip
        is_target = np.random.random() < TARGET_PROBABILITY

        # draw cross for 800ms
        draw_fixation()
        start = time.time()
        while time.time() - start < (ISI - STIMULUS_DURATION) / 1000.0:
            collect_eeg()
            clock.tick(60)

        # draw square
        draw_stimulus(is_target)
        _, stim_time = inlet.pull_sample(timeout=0.0)
        if stim_time is None:
            stim_time = time.time()

        # hold it on screen
        start = time.time()
        while time.time() - start < STIMULUS_DURATION / 1000.0:
            collect_eeg()
            clock.tick(60)

        # keep collecting for another 800ms
        start = time.time()
        while time.time() - start < EPOCH_END / 1000.0:
            collect_eeg()
            clock.tick(60)

        # sort
        epoch = extract_epoch(stim_time, samples_before, samples_after)
        if epoch is not None:
            if is_target:
                target_epochs.append(epoch)
            else:
                standard_epochs.append(epoch)

    return True

# Entry Point

try:
    success = run_experiment() # returns bool
    if success:
        print("Target epochs: " + str(len(target_epochs))) 
        print("Standard epochs: " + str(len(standard_epochs)))
        if len(target_epochs) > 5 and len(standard_epochs) > 5:
            was_p300_detected(target_epochs, standard_epochs)
        else:
            print("Not enough epochs for analysis.")
except Exception as e:
    print("Error: " + str(e))
    import traceback
    traceback.print_exc()
finally:
    pygame.quit()
    print("Experiment ended.")
