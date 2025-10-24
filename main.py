"""
main.py - Bootstrap GPU-accelerated real-time audio visualizer.

Audio pipeline:
  1. AudioCapture thread: WASAPI loopback → non-blocking queue
  2. UI thread (60 FPS): Drain queue → update waveform ring buffer → FFT (GPU/CPU) → plot
  3. Clean exit: Set running=False → join threads → close UI

Constraints:
  - Shared mode only (no exclusive)
  - No volume changes
  - Proper try/finally cleanup
"""

import sys
import signal
from typing import Optional

from PyQt6.QtWidgets import QApplication

from audio import AudioCapture
from ui import AudioVisualizer
from dsp import GPU_ENABLED


# Constants
SR = 48000
CHUNK = 2048
FFT_SIZE = 4096
WAVE_VISIBLE_SEC = 0.25
DB_FLOOR = -100.0
UI_FPS = 60
CHANNEL = 0


def main():
    """Main entry point."""
    audio: Optional[AudioCapture] = None
    
    try:
        print(f"Starting GPU-Audio-Scope...")
        print(f"  Sample Rate: {SR} Hz")
        print(f"  Chunk Size: {CHUNK} frames")
        print(f"  FFT Size: {FFT_SIZE}")
        print(f"  GPU: {'Enabled' if GPU_ENABLED else 'CPU fallback'}")
        print()
        
        # Initialize audio capture
        print("Initializing WASAPI loopback...")
        audio = AudioCapture(chunk=CHUNK, samplerate=SR, queue_size=32)
        
        # Start recording thread
        print("Starting audio capture thread...")
        audio.start()
        print("Audio capture running.")
        print()
        
        # Create Qt app and visualizer
        print("Initializing PyQt6 visualizer...")
        app = QApplication(sys.argv)
        
        visualizer = AudioVisualizer(
            audio=audio,
            sr=SR,
            chunk=CHUNK,
            fft_size=FFT_SIZE,
            wave_visible_sec=WAVE_VISIBLE_SEC,
            db_floor=DB_FLOOR,
            ui_fps=UI_FPS,
            channel=CHANNEL
        )
        
        visualizer.show()
        print("Visualization window opened.")
        print("Close window or Ctrl+C to exit.\n")
        
        # Run app
        sys.exit(app.exec())
    
    except KeyboardInterrupt:
        print("\n[main] Interrupted by user (Ctrl+C)")
    
    except Exception as e:
        print(f"\n[main] Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Always cleanup audio
        print("\n[main] Cleaning up...")
        if audio is not None:
            try:
                audio.stop()
                print("[main] Audio capture stopped.")
            except Exception as e:
                print(f"[main] Audio cleanup error: {e}")
        
        print("[main] Done. Goodbye!")


if __name__ == "__main__":
    main()
