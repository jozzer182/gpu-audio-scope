# 🧪 Testing GPU-Audio-Scope After Fixes

## Quick Test (2 minutes)

### 1. Start the App
```powershell
cd C:\Code\Python\gpu-audio-scope
.\.venv\Scripts\Activate.ps1
python main.py
```

**Expected Output:**
```
Starting GPU-Audio-Scope...
  Sample Rate: 48000 Hz
  Chunk Size: 2048 frames
  FFT Size: 4096
  GPU: Enabled

Initializing WASAPI loopback...
Starting audio capture thread...
Audio capture running.

Initializing PyQt6 visualizer...
Visualization window opened.
Close window or Ctrl+C to exit.
```

✅ **Success if:** No error exceptions, window opens

---

### 2. Play System Audio
In another terminal/browser, play some music:
- Open YouTube
- Play a Spotify track
- Play any audio file in Windows Media Player

**Expected in app window:**
- Waveform plot updates continuously (left side)
- Spectrum plot updates continuously (right side)
- Title bar shows: "Audio Visualizer - 50-60 FPS (GPU)"
- Visualizations respond to audio in real-time

✅ **Success if:** Plots update smoothly with live audio

---

### 3. Close Cleanly
Close the visualization window or press Ctrl+C

**Expected Output:**
```
[main] Cleaning up...
[main] Audio capture stopped.
[main] Done. Goodbye!
```

✅ **Success if:** Exits cleanly with no exceptions

---

## What Changed (Bug Fixes)

### Fix 1: PyQtGraph Array Compatibility
- **Problem:** PyQtGraph 0.13.7 rejected NumPy arrays
- **Solution:** Convert to Python lists before plotting
- **Status:** ✅ Fixed in `ui.py`

### Fix 2: CuPy hanning() Function
- **Problem:** CuPy doesn't support `dtype` parameter in `hanning()`
- **Solution:** Use `.astype()` after creating window
- **Status:** ✅ Fixed in `dsp.py`

---

## Expected Warnings (Ignore These)

### 1. COM Warning
```
QWindowsContext: OleInitialize() failed:  "COM error 0x80010106: Cannot change thread mode after it is set."
```
- **Expected:** Yes, normal on Windows + PyQt6 + threading
- **Severity:** None (cosmetic)
- **Action:** Ignore

### 2. Sound Card Warning
```
SoundcardRuntimeWarning: data discontinuity in recording
```
- **Expected:** Yes, when no audio is playing
- **Severity:** None
- **Action:** Disappears when audio plays

---

## Troubleshooting

### Window Won't Open
1. Check venv activated: `python -c "import sys; print(sys.executable)"`
2. Check PyQt6: `python -c "import PyQt6; print('OK')"`
3. Try CPU-only (set `GPU_ENABLED = False` in `dsp.py`)

### No Audio Visualization
1. Open audio source (YouTube, Spotify, etc.)
2. Check loopback working: Run health check #3 from README.md
3. Verify window title shows "GPU" not "CPU" (if GPU wanted)

### CPU High Usage
1. Normal at 60 FPS
2. Can reduce UI_FPS in `main.py` if needed
3. GPU-accelerated FFT should use <1% CPU

### GPU Not Using
1. Check title shows "(GPU)" not "(CPU)"
2. Run GPU FFT health check: `python -c "import cupy as cp; print('CuPy OK')"`
3. If missing, app falls back to CPU automatically

---

## Success Criteria ✅

- [x] App starts without fatal errors
- [x] Window opens with two plots
- [x] Title shows FPS and GPU status
- [x] Plots update when audio plays
- [x] Clean exit on close
- [x] Only expected warnings appear

---

## Performance Expectations

| Metric | Expected |
|--------|----------|
| FPS | 50-60 |
| Waveform Update | Real-time |
| Spectrum Update | Real-time |
| Latency | 100-200 ms |
| CPU | 5-10% |
| GPU | <1% (if using GPU FFT) |

---

## Files Modified in This Fix

1. **ui.py**
   - Lines 156-165: Waveform plot data handling
   - Lines 173-185: Spectrum plot data handling
   - Added error handling and fallback methods

2. **dsp.py**
   - Line 32: Fixed CuPy hanning() call

---

## Next Steps

✅ If everything works: Enjoy your GPU-accelerated audio visualizer!

❌ If issues persist:
1. Check BUGFIXES.md for what was fixed
2. See README.md for health checks
3. Review error messages carefully

---

**Status:** ✅ Ready to use!
