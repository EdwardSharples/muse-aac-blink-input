import numpy as np
from pylsl import StreamInlet, resolve_stream
from collections import deque
import time
import pyautogui

class MuseGestureDetector:
    def __init__(self, window_size=250, blink_threshold=-100, eyebrow_threshold=80):
        self.window_size = window_size
        self.blink_threshold = blink_threshold
        self.eyebrow_threshold = eyebrow_threshold # Save the settings so other methods can access them
        
        self.buffers = {
            'TP9': deque(maxlen=window_size), # Create a rolling buffer (temp storage) for each of the 4 Muse electrodes using deque
            'AF7': deque(maxlen=window_size), # deque is used over a regular array because it automatically drops
            'AF8': deque(maxlen=window_size), # the oldest sample when full, and the handy maxlen function
            'TP10': deque(maxlen=window_size)
        }
        
        self.last_blink_time = 0
        self.last_eyebrow_time = 0
        self.cooldown = 0.3
        
        print("Connecting to Muse LSL stream...")
        streams = resolve_stream('type', 'EEG') # resolve_stream returns a list of all available EEG streams. Saved to streams to access 1
        self.inlet = StreamInlet(streams[0]) # Saved to self to use later ouside of __init__. StreamInlet opens connection to stream
        print("Connected! Starting detection...\n")
        
    def detect_blink(self):
        if len(self.buffers['TP9']) < self.window_size: # if we haven't collected enough samples yet we don't try to detect anything
            return False
            
        tp9_data = np.array(self.buffers['TP9'])
        tp10_data = np.array(self.buffers['TP10']) # Turn the deques to arrays to do maths on them
        
        tp9_baseline = np.median(tp9_data)
        tp10_baseline = np.median(tp10_data) # calculate median of 250 samples as the baseline
        
        tp9_spike = np.min(tp9_data[-50:]) - tp9_baseline # take the minimum value from the last 50 samples and minus the baseline
        tp10_spike = np.min(tp10_data[-50:]) - tp10_baseline # the 50 samples acts as a detection window
        
        if tp9_spike < self.blink_threshold and tp10_spike < self.blink_threshold:
            current_time = time.time() # we make note of the time
            if current_time - self.last_blink_time > self.cooldown: # to make sure there isn't multiple inputs for just one blink
                self.last_blink_time = current_time
                return True
        return False
    
    def detect_eyebrow_raise(self):
        if len(self.buffers['AF7']) < self.window_size:
            return False
            
        af7_data = np.array(self.buffers['AF7'])
        af8_data = np.array(self.buffers['AF8'])
        
        af7_baseline = np.median(af7_data)
        af8_baseline = np.median(af8_data)
        
        af7_spike = np.max(af7_data[-50:]) - af7_baseline
        af8_spike = np.max(af8_data[-50:]) - af8_baseline
        
        if af7_spike > self.eyebrow_threshold and af8_spike > self.eyebrow_threshold:
            current_time = time.time()
            if current_time - self.last_eyebrow_time > self.cooldown:
                self.last_eyebrow_time = current_time
                return True
        return False
    
    def run(self):
        try:
            while True: # runs forever
                sample, timestamp = self.inlet.pull_sample() # reach into stream, grabs next available EEG sample. 4 numbers and timestamp
                
                self.buffers['TP9'].append(sample[0])
                self.buffers['AF7'].append(sample[1])
                self.buffers['AF8'].append(sample[2])
                self.buffers['TP10'].append(sample[3]) # append each number from the list and append it to each buffer
                
                if self.detect_blink():
                    print("👁️  BLINK detected! → YES")
                    pyautogui.press('space')  # Press spacebar on blink

                if self.detect_eyebrow_raise():
                    print("🤨 EYEBROW RAISE detected! → NO")
                    
        except KeyboardInterrupt:
            print("\n\nStopping detection. Goodbye!")

if __name__ == "__main__":

    print("Muse EEG Blink Detector")
    print("\n")
    print("Instructions:")
    print("Blink your eyes → 'YES' + Spacebar")
    print("Raise your eyebrows → 'NO'")
    print("\nMake sure muselsl is streaming data!")
    print("(Run: muselsl stream)\n")
    
    detector = MuseGestureDetector(
        window_size=250,
        blink_threshold=-100,
        eyebrow_threshold=80
    )
    
    detector.run() # call the detector objects run function
