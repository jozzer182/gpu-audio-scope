# GPU Audio Scope - Real-Time Audio Visualizer (Windows)

A high-performance Windows real-time audio visualizer with GPU-accelerated FFT, built with PyQt6 and PyQtGraph.

**Features:**
- 🎵 Real-time waveform and spectrum visualization
- 🚀 GPU-accelerated FFT via CuPy (NVIDIA CUDA 13.0)
- 🎯 60 FPS smooth updates with live FPS/GPU status
- 🔊 WASAPI loopback audio capture (system output)
- 🛡️ Safe audio handling (no volume changes, shared-mode only)
- 💾 Non-blocking audio queue (drop-on-full policy for stable latency)

## Requirements

- **OS:** Windows 11
- **GPU:** NVIDIA (GeForce RTX 5060+) with CUDA 13.0 support
- **Python:** 3.12 in virtualenv
- **Audio:** WASAPI loopback capable (usually enabled by default)

## Installation

### 1. Create and Activate Virtual Environment

```powershell
cd C:\Code\Python\gpu-audio-scope
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

**Exact package versions (pinned in `requirements.txt`):**
- soundcard==0.4.5
- numpy==1.26.4 (avoids deprecated `fromstring`)
- pyqtgraph==0.13.7
- PyQt6==6.10.0
- cupy-cuda13x==13.6.0 (GPU FFT backend)
- vispy==0.15.2 (optional, for advanced visualization)

## Terminal Health Checks (Run These First)

Before running the app, verify your setup with these PowerShell checks:

### 1. Verify venv and Packages

```powershell
Set-Location C:\Code\Python\gpu-audio-scope
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
pip show soundcard numpy pyqtgraph PyQt6 cupy-cuda13x
```

**Expected output:** Shows paths/versions for all packages.

---

### 2. Safe Beep Test (Confirms Speaker Output)

```powershell
@'
import numpy as np, soundcard as sc
spk = sc.default_speaker()
sr = 48000
t = np.linspace(0, 0.5, int(sr*0.5), endpoint=False, dtype=np.float32)
tone = 0.20*np.sin(2*np.pi*440*t).astype(np.float32)
with spk.player(samplerate=sr) as p:
    p.play(tone)
print("Beep OK")
'@ | python -
```

**Expected output:** You hear a 440 Hz beep for ~0.5 seconds, then `Beep OK`.

---

### 3. Loopback Sanity Check (WASAPI Capture)

Play audio on your system (e.g., YouTube, music), then run:

```powershell
@'
import soundcard as sc, numpy as np
spk = sc.default_speaker()
mic = sc.get_microphone(spk.name, include_loopback=True)
sr, frames = 48000, 2048
with mic.recorder(samplerate=sr) as rec:
    data = rec.record(numframes=frames)
rms = float(np.sqrt(np.mean(np.square(data))))
print("Loopback RMS:", rms)
'@ | python -
```

**Expected output:** If audio is playing, `Loopback RMS: <value > 0.01>`. If silent, expect `Loopback RMS: <value ≈ 0>`.

---

### 4. GPU FFT Quick Check (CuPy/CUDA)

```powershell
@'
import cupy as cp
x = cp.random.randn(1_048_576, dtype=cp.float32)
y = cp.fft.rfft(x)
cp.cuda.Device().synchronize()
print("CuPy FFT OK:", y.shape)
'@ | python -
```

**Expected output:** `CuPy FFT OK: (524289,)` (or similar size depending on FFT).

If you see `ModuleNotFoundError: No module named 'cupy'`, CuPy isn't installed correctly. The app will fall back to CPU FFT.

---

## Running the Visualizer

Once health checks pass:

```powershell
python .\main.py
```

A window opens showing:
- **Left pane:** Waveform (time-domain, last 250 ms of audio)
- **Right pane:** Spectrum (frequency-domain, 0 Hz to Nyquist, in dBFS)
- **Title bar:** Live FPS counter + GPU/CPU indicator

Play any system audio (YouTube, Spotify, etc.) and watch it visualize in real time.

### Keyboard Shortcuts

- **Close window:** Exit (Ctrl+C in terminal also works)
- All cleanup happens automatically on close.

---

## Troubleshooting

### "No loopback microphone found"

**Symptom:** `RuntimeError: No loopback mic for speaker 'Device Name'`

**Causes:**
- WASAPI loopback not enabled on your audio device
- Stereo Mix / What U Hear not enabled

**Fix:**
1. Right-click speaker icon (system tray) → Sound Settings
2. Go to **Advanced** → **App volume and device preferences**
3. For the audio app you're testing (YouTube, etc.), ensure output device is your speaker
4. Enable "Stereo Mix" (varies by audio driver):
   - Right-click speaker icon → Open Sound settings
   - **Volume mixer** → Find "Stereo Mix" or "What U Hear" → Enable it
   - OR: Device Manager → Sound, Video → [Your Audio Device] → Right-click → Enable

Then retry `main.py`.

---

### Visualization Jerky or FPS Low

**Symptom:** Title shows ~15 FPS instead of ~60 FPS.

**Causes:**
- GPU memory pressure
- CPU bottleneck on FFT (using NumPy instead of CuPy)
- Other processes consuming GPU

**Fixes:**
1. Check GPU FFT check passes (test #4 above).
2. Close other GPU-heavy apps (games, CUDA debuggers).
3. Reduce FFT size (edit `FFT_SIZE` in `main.py`).

---

### Audio Stops Mid-Run (Loopback RMS Goes to ~0)

**Symptom:** Waveform and spectrum freeze or go silent.

**Causes:**
- WASAPI endpoint disconnected (rare)
- System audio device changed
- Audio service hiccup

**Fixes:**
1. Close and rerun `main.py` (cleanup is automatic).
2. If issue persists, restart audio services:

```powershell
# Optional restart (no admin required for most cases)
Get-Process -Name python -ErrorAction SilentlyContinue | Stop-Process -Force
```

3. If system volume stuck at 0 (very rare), restart Windows audio engine (requires admin):

```powershell
# Run as Administrator
Stop-Process -Name audiodg -Force -ErrorAction SilentlyContinue
sc stop Audiosrv
sc stop AudioEndpointBuilder
sc stop MMCSS

# Wait ~2 seconds, then start
sc start AudioEndpointBuilder
sc start Audiosrv
sc start MMCSS
```

---

### "CuPy FFT OK" Fails / Module Not Found

**Symptom:** Test #4 shows `ModuleNotFoundError: No module named 'cupy'`.

**Causes:**
- CuPy not installed or wrong CUDA version
- CUDA toolkit not found on system

**Fallback:**
- The app automatically falls back to CPU FFT (slower, but works)
- Title bar will show "CPU" instead of "GPU"
- FFT still runs at 60 FPS for small FFT sizes

**To fix:**
1. Reinstall CuPy for your CUDA version:
```powershell
pip uninstall cupy-cuda13x -y
pip install cupy-cuda13x==13.6.0
```
2. Verify NVIDIA driver: `nvidia-smi` in PowerShell.
3. If missing, install from nvidia.com (driver 581.29+).

---

### "No default speaker found"

**Symptom:** `RuntimeError: No default speaker found`

**Causes:**
- No audio devices detected
- Audio service not running

**Fixes:**
1. Verify speaker in Windows Settings → Sound
2. Restart audio service (see above)

---

### PyQt6 Window Won't Open / Crashes

**Symptom:** Process exits silently or `ImportError: No module named 'PyQt6'`.

**Causes:**
- PyQt6 installation issue
- Qt platform plugin missing

**Fixes:**
1. Reinstall PyQt6:
```powershell
pip uninstall PyQt6 PyQt6-Qt6 PyQt6-sip -y
pip install PyQt6==6.10.0
```
2. On some Windows setups, disable GPU rendering:
```powershell
$env:QT_QPA_PLATFORM="windows"
python .\main.py
```

---

## Performance Notes

### GPU Utilization

- FFT runs on GPU (CuPy, CUDA 13.0 via cuFFT)
- Results transferred to CPU only for plotting
- Memory footprint: ~50 MB for buffers + VRAM

### CPU Usage

- Audio capture: ~1-2% (dedicated thread)
- UI update: ~5-10% (60 FPS with PyQtGraph rendering)
- FFT: <1% if GPU enabled, ~3-5% if CPU fallback

### Latency

- Audio-to-visualization: ~100-200 ms (non-blocking queue, frame drops on queue full)
- Display refresh: ~16 ms @ 60 FPS

---

## Engineering Constraints (Audio Safety)

These constraints prevent audio lockups and ensure clean shutdown:

1. **Shared-Mode Only:** Never uses exclusive audio mode (prevents endpoint conflicts)
2. **No Volume Changes:** Code never touches system or endpoint volume
3. **Proper Cleanup:** WASAPI recorder always closed via `try/finally` context manager
4. **Non-Blocking Queue:** Drops oldest frames if queue fills (no thread blocking → no latency creep)
5. **Join Timeout:** Audio thread joined with 2-second timeout on shutdown (prevents hang)

---

## Project Structure

```
gpu-audio-scope/
├── main.py              # Bootstrap, constants, cleanup
├── audio.py             # AudioCapture (WASAPI loopback, non-blocking queue)
├── dsp.py               # GPU/CPU FFT utilities (CuPy + NumPy fallback)
├── ui.py                # PyQtGraph visualizer (waveform + spectrum)
├── requirements.txt     # Pinned package versions
└── README.md            # This file
```

---

## API Reference

### AudioCapture (audio.py)

```python
from audio import AudioCapture

# Create and start
audio = AudioCapture(chunk=2048, samplerate=48000, queue_size=32)
audio.start()

# Drain queue (non-blocking)
try:
    data = audio.queue.get_nowait()  # shape: (2048, 2) float32
except queue.Empty:
    pass

# Stop (thread-safe)
audio.stop()
```

### DSP Utils (dsp.py)

```python
from dsp import GPU_ENABLED, rfft_mag_db, rfftfreq, hann_window

# Check GPU
print(f"GPU available: {GPU_ENABLED}")

# Compute spectrum in dB
mag_db = rfft_mag_db(
    audio_chunk,
    fft_size=4096,
    on_gpu=GPU_ENABLED,
    db_floor=-100.0
)

# Frequency axis
freq = rfftfreq(fft_size=4096, samplerate=48000)
```

### Visualizer (ui.py)

```python
from ui import AudioVisualizer

viz = AudioVisualizer(
    audio=audio_capture,
    sr=48000,
    chunk=2048,
    fft_size=4096,
    wave_visible_sec=0.25,
    db_floor=-100.0,
    ui_fps=60,
    channel=0
)
viz.show()  # PyQt6 window
```

---

## Advanced Usage

### CPU-Only Mode (Disable GPU FFT)

Edit `dsp.py` and force NumPy:

```python
GPU_ENABLED = False  # Override auto-detect
```

Then run `main.py`.

### Custom FFT Size or FPS

Edit constants in `main.py`:

```python
FFT_SIZE = 8192  # Finer frequency resolution
UI_FPS = 120     # Higher refresh (if GPU can handle)
```

### Multi-Channel Display

Edit `CHANNEL` in `main.py` and `ui.py`:

```python
CHANNEL = 1  # Right channel instead of left
```

---

## License & Credits

Built for real-time audio visualization on Windows with NVIDIA GPU support.

Uses:
- **SoundCard** (BSD 3-Clause) - WASAPI audio capture
- **NumPy** (BSD) - CPU FFT fallback
- **CuPy** (MIT) - GPU FFT via CUDA
- **PyQtGraph** (MIT) - Fast plotting
- **PyQt6** (GPL v3) - UI framework

---

## Support

If issues persist after troubleshooting:

1. Verify all health checks pass (tests #1-4 above)
2. Check `nvidia-smi` shows your GPU and driver version
3. Ensure Python 3.12 in venv
4. Try CPU-only mode (disable GPU FFT)
5. Review Windows Event Viewer → Windows Logs → System for audio service errors

---

**Version:** 1.0  
**Last Updated:** October 2025  
**Tested:** Windows 11 + RTX 5060 + CUDA 13.0 + Python 3.12
