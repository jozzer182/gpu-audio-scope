"""
ui.py - Real-time audio visualization with PyQtGraph and PyQt6.

- Waveform plot (time domain, last 250 ms)
- Spectrum plot (frequency domain, dBFS)
- 60 FPS update with GPU FFT support
- FPS and GPU status in window title
- Clean shutdown with proper resource cleanup
"""

import sys
import queue
import time
from typing import Optional

import numpy as np
import pyqtgraph as pg
from PyQt6.QtWidgets import QMainWindow, QVBoxLayout, QHBoxLayout, QWidget
from PyQt6.QtCore import QTimer

from audio import AudioCapture
from dsp import GPU_ENABLED, rfft_mag_db, rfftfreq


class AudioVisualizer(QMainWindow):
    """Main visualization window with waveform and spectrum."""
    
    def __init__(
        self,
        audio: AudioCapture,
        sr: int = 48000,
        chunk: int = 2048,
        fft_size: int = 4096,
        wave_visible_sec: float = 0.25,
        db_floor: float = -100.0,
        ui_fps: int = 60,
        channel: int = 0
    ):
        """Initialize visualizer.
        
        Args:
            audio: AudioCapture instance
            sr: Sample rate (Hz)
            chunk: Chunk size (frames)
            fft_size: FFT size
            wave_visible_sec: Waveform window duration (sec)
            db_floor: dB floor for spectrum
            ui_fps: Target UI update rate (Hz)
            channel: Channel to display (0 = left)
        """
        super().__init__()
        
        self.audio = audio
        self.sr = sr
        self.chunk = chunk
        self.fft_size = fft_size
        self.db_floor = db_floor
        self.channel = channel
        self.running = True
        
        # Waveform ring buffer - store as flat list of samples, not chunks
        self.wave_buffer_len = int(sr * wave_visible_sec)
        self.wave_buffer = []  # Will be manually managed to maintain size
        
        # Frequency axis
        self.freq_axis = rfftfreq(fft_size, sr)
        self.nyquist = sr / 2.0
        
        # FPS tracking
        self.frame_count = 0
        self.last_time = time.time()
        self.fps = 0.0
        
        # Setup UI
        self.setup_ui()
        
        # QTimer for updates
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_plots)
        self.timer.start(1000 // ui_fps)  # ~60 FPS
    
    def setup_ui(self):
        """Create waveform and spectrum plots."""
        self.setWindowTitle("Audio Visualizer - Initializing...")
        self.setGeometry(100, 100, 1400, 600)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        
        # Main layout
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(10)
        
        # Waveform plot
        self.wave_plot = pg.PlotWidget(
            title="Waveform (Last 250 ms)",
            labels={"bottom": "Time (ms)", "left": "Amplitude"}
        )
        self.wave_plot.setYRange(-1.0, 1.0)
        self.wave_plot.setBackground("k")
        self.wave_plot.showGrid(x=True, y=True, alpha=0.3)
        self.wave_line = self.wave_plot.plot(
            pen=pg.mkPen(color="c", width=1.5)
        )
        
        # Spectrum plot
        self.spec_plot = pg.PlotWidget(
            title="Spectrum",
            labels={"bottom": "Frequency (Hz)", "left": "Magnitude (dB)"}
        )
        self.spec_plot.setYRange(self.db_floor, 0.0)
        self.spec_plot.setXRange(0.0, self.nyquist)
        self.spec_plot.setBackground("k")
        self.spec_plot.showGrid(x=True, y=True, alpha=0.3)
        self.spec_line = self.spec_plot.plot(
            pen=pg.mkPen(color="y", width=1.5)
        )
        
        # Add to layout
        main_layout.addWidget(self.wave_plot, stretch=1)
        main_layout.addWidget(self.spec_plot, stretch=1)
    
    def update_plots(self):
        """Drain queue, update waveform and spectrum, refresh FPS."""
        # Drain all pending blocks, keep latest
        latest_block = None
        try:
            while True:
                latest_block = self.audio.queue.get_nowait()
        except queue.Empty:
            pass
        
        # If no new data, skip update
        if latest_block is None:
            return
        
        # Update waveform ring buffer
        for frame in latest_block:
            if isinstance(frame, np.ndarray):
                # frame is shape (2048, 2) for stereo audio
                if frame.ndim > 1:
                    # Extract the requested channel and flatten
                    self.wave_buffer.extend(frame[:, self.channel].tolist())
                else:
                    self.wave_buffer.extend(frame.tolist())
            else:
                self.wave_buffer.append(frame)
        
        # Keep buffer to desired length (trim from front)
        if len(self.wave_buffer) > self.wave_buffer_len:
            self.wave_buffer = self.wave_buffer[-self.wave_buffer_len:]
        
        # Plot waveform
        if len(self.wave_buffer) > 0:
            wave_array = np.array(self.wave_buffer, dtype=np.float32)
            time_axis = np.linspace(
                0,
                len(wave_array) / self.sr * 1000,  # ms
                len(wave_array)
            )
            try:
                # Convert to lists for PyQtGraph 0.13.7 compatibility
                self.wave_line.setData(time_axis.tolist(), wave_array.tolist())
            except Exception as e:
                # Fallback: try with numpy arrays directly
                try:
                    self.wave_line.setData(x=time_axis, y=wave_array)
                except Exception as e2:
                    pass  # Silent fail on plot update
        
        # Compute and plot spectrum
        if len(self.wave_buffer) >= self.chunk:
            # Get latest chunk_size samples for FFT
            chunk_array = np.array(self.wave_buffer[-self.chunk:], dtype=np.float32)
            
            # GPU or CPU FFT
            mag_db = rfft_mag_db(
                chunk_array,
                self.fft_size,
                on_gpu=GPU_ENABLED,
                db_floor=self.db_floor
            )
            
            try:
                # Convert to lists for PyQtGraph 0.13.7 compatibility
                self.spec_line.setData(self.freq_axis.tolist(), mag_db.tolist())
            except Exception as e:
                # Fallback: try with numpy arrays directly
                try:
                    self.spec_line.setData(x=self.freq_axis, y=mag_db)
                except Exception as e2:
                    pass  # Silent fail on plot update
        
        # Update FPS and title
        self.frame_count += 1
        now = time.time()
        elapsed = now - self.last_time
        if elapsed >= 1.0:
            self.fps = self.frame_count / elapsed
            self.frame_count = 0
            self.last_time = now
            
            gpu_status = "GPU" if GPU_ENABLED else "CPU"
            self.setWindowTitle(
                f"Audio Visualizer - {self.fps:.1f} FPS ({gpu_status})"
            )
    
    def closeEvent(self, event):
        """Clean shutdown on window close."""
        self.running = False
        self.timer.stop()
        self.audio.stop()
        event.accept()
