"""
audio.py - WASAPI loopback audio capture with non-blocking queue.

Captures system audio via loopback microphone on Windows using WASAPI.
Runs in a daemon thread, drops frames when queue is full (no blocking).
Ensures proper cleanup with try/finally to prevent endpoint locks.
"""

import threading
import queue
from typing import Optional
import numpy as np
import soundcard as sc


class AudioCapture:
    """Thread-safe WASAPI loopback audio capture.
    
    - Non-blocking queue with drop-on-full policy
    - Daemon thread for recording
    - Proper context manager cleanup to prevent audio locks
    """
    
    def __init__(self, chunk: int = 2048, samplerate: int = 48000, 
                 queue_size: int = 32):
        """Initialize audio capture.
        
        Args:
            chunk: Frame count per record block
            samplerate: Sample rate in Hz
            queue_size: Max pending blocks in queue (drops oldest if full)
        """
        self.chunk = chunk
        self.samplerate = samplerate
        self.queue = queue.Queue(maxsize=queue_size)
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # Find default speaker and loopback mic (WASAPI shared mode)
        try:
            self.speaker = sc.default_speaker()
            if self.speaker is None:
                raise RuntimeError("No default speaker found")
            self.mic = sc.get_microphone(
                self.speaker.name, 
                include_loopback=True
            )
            if self.mic is None:
                raise RuntimeError(
                    f"No loopback mic for speaker '{self.speaker.name}'"
                )
        except Exception as e:
            raise RuntimeError(f"Audio device init failed: {e}")
    
    def start(self):
        """Start recording thread."""
        if self.running:
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._record_loop, daemon=True)
        self.thread.start()
    
    def stop(self):
        """Stop recording and join thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
            self.thread = None
    
    def _record_loop(self):
        """Main recording loop (runs in daemon thread).
        
        - Opens WASAPI loopback recorder in shared mode
        - Records blocks and puts them in queue
        - If queue is full, drops oldest block (non-blocking)
        - Ensures recorder context exits on error
        """
        try:
            with self.mic.recorder(
                samplerate=self.samplerate,
                channels=None  # Capture all channels (stereo)
            ) as rec:
                while self.running:
                    try:
                        # Record one block of frames (non-blocking)
                        data = rec.record(numframes=self.chunk)
                        
                        # Ensure float32
                        if data.dtype != np.float32:
                            data = data.astype(np.float32)
                        
                        # Non-blocking put: drop if queue is full
                        try:
                            self.queue.put_nowait(data)
                        except queue.Full:
                            # Queue full: drop oldest block (don't block)
                            try:
                                self.queue.get_nowait()
                                self.queue.put_nowait(data)
                            except queue.Empty:
                                pass
                    
                    except Exception as e:
                        print(f"[AudioCapture] Record error: {e}")
                        if self.running:
                            break
        
        except Exception as e:
            print(f"[AudioCapture] Recorder init failed: {e}")
        finally:
            # Ensure context manager exits; WASAPI handle cleaned up
            pass
