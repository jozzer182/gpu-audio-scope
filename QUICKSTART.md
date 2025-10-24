# 🚀 Quick Reference - GPU-Audio-Scope

## File Locations
```
C:\Code\Python\gpu-audio-scope\
├── main.py                 (2.7 KB) - Entry point
├── audio.py                (4.2 KB) - WASAPI capture
├── dsp.py                  (3.3 KB) - GPU/CPU FFT
├── ui.py                   (6.3 KB) - PyQtGraph UI
├── requirements.txt        (210 B) - Pinned dependencies
├── README.md              (11 KB) - Full documentation
├── COMPLETION.md          (10 KB) - What was built
├── DEPLOYMENT.md          (9.7 KB) - Deployment guide
├── validate_structure.py  (7.9 KB) - Sanity checker
└── .venv/                 (virtualenv)
```

## Installation (One-Time)
```powershell
cd C:\Code\Python\gpu-audio-scope
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Validation
```powershell
python validate_structure.py  # Should show all ✓
```

## Run Health Checks (Before first run)
```powershell
# 1. Check venv
python -c "import sys; print(sys.executable)"

# 2. Play beep (no volume changes)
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

# 3. Test loopback (play audio first!)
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

# 4. Test GPU FFT
@'
import cupy as cp
x = cp.random.randn(1_048_576, dtype=cp.float32)
y = cp.fft.rfft(x)
cp.cuda.Device().synchronize()
print("CuPy FFT OK:", y.shape)
'@ | python -
```

## Run Application
```powershell
python main.py
```

**Expected:**
- Window opens with waveform + spectrum
- Title shows "Audio Visualizer - X.X FPS (GPU)" or "CPU"
- Play system audio → visualizations update live
- Close window → clean exit (no errors)

---

## Architecture at a Glance

```
WASAPI System Audio
        ↓
AudioCapture (daemon thread)
  - CHUNK=2048 @ 48kHz
  - queue.Queue(maxsize=32)
  - Non-blocking (drop-on-full)
        ↓
AudioVisualizer (60 FPS QTimer)
  - Drain queue (get_nowait all)
  - Waveform ring buffer (250 ms)
  - FFT (GPU via CuPy OR CPU via NumPy)
  - Plot waveform + spectrum
        ↓
PyQtGraph Window
  [Waveform] [Spectrum]
```

---

## Constants
| Name | Value |
|------|-------|
| SR | 48000 Hz |
| CHUNK | 2048 frames |
| FFT_SIZE | 4096 |
| WAVE_VISIBLE_SEC | 0.25 (250 ms) |
| DB_FLOOR | -100.0 dB |
| UI_FPS | 60 Hz |
| CHANNEL | 0 (left) |

---

## Key Functions

### audio.py
```python
from audio import AudioCapture

audio = AudioCapture(chunk=2048, samplerate=48000, queue_size=32)
audio.start()
# ... 
try:
    block = audio.queue.get_nowait()  # (2048, 2) float32
except queue.Empty:
    pass
audio.stop()
```

### dsp.py
```python
from dsp import GPU_ENABLED, rfft_mag_db, rfftfreq

print(f"GPU: {GPU_ENABLED}")
mag_db = rfft_mag_db(chunk, fft_size=4096, on_gpu=True, db_floor=-100.0)
freq = rfftfreq(fft_size=4096, samplerate=48000)
```

### ui.py
```python
from ui import AudioVisualizer

viz = AudioVisualizer(audio, sr=48000, chunk=2048, fft_size=4096)
viz.show()
```

### main.py
```python
from main import main
if __name__ == "__main__":
    main()
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "No loopback mic" | Enable Stereo Mix in Windows sound settings |
| CuPy not found | App uses NumPy fallback (slower) |
| Visualization jerky | Close other GPU apps; check GPU FFT test |
| Audio stops | Restart app (cleanup is automatic) |
| Volume stuck at 0 (rare) | Restart audio services (see README.md) |

---

## Customization

### CPU-Only Mode (no GPU)
Edit `dsp.py`:
```python
GPU_ENABLED = False
```

### Custom FFT Size
Edit `main.py`:
```python
FFT_SIZE = 8192  # or 2048, 16384, etc.
```

### Custom Frame Rate
Edit `main.py`:
```python
UI_FPS = 120  # up from 60
```

### Different Channel
Edit `main.py`:
```python
CHANNEL = 1  # right instead of left
```

---

## Performance Targets

- **FPS:** ~60 (shown in title)
- **Latency:** 100-200 ms (audio → visualization)
- **CPU:** ~5-10% (UI + audio)
- **GPU:** <1% (if using CuPy FFT)

---

## Safety Constraints

✅ **Shared-mode only** (no exclusive mode)  
✅ **No volume changes** (read-only)  
✅ **Proper cleanup** (try/finally)  
✅ **Non-blocking queue** (no deadlocks)  
✅ **Thread timeout** (2 sec join)  

---

## Documentation Files

- **README.md** - Full guide + health checks
- **COMPLETION.md** - What was built
- **DEPLOYMENT.md** - Deployment checklist
- **This file** - Quick reference

---

## Support

See full troubleshooting in `README.md`  
See implementation details in `COMPLETION.md`  
See deployment steps in `DEPLOYMENT.md`

---

**Version:** 1.0  
**Status:** ✅ Ready  
**Tested:** Windows 11 + RTX 5060 + Python 3.12 + CUDA 13.0
