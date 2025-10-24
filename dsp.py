"""
dsp.py - GPU/CPU FFT utilities with automatic fallback.

Detects NVIDIA GPU availability and uses CuPy for GPU-accelerated FFT.
Falls back to NumPy if CuPy unavailable.
Includes window functions, magnitude-to-dB conversion, and frequency axis.
"""

import numpy as np
from typing import Tuple

# Detect GPU availability
try:
    import cupy as cp
    GPU_ENABLED = True
except ImportError:
    GPU_ENABLED = False
    cp = None


def hann_window(n: int, on_gpu: bool = False) -> np.ndarray:
    """Hann window function.
    
    Args:
        n: Window length
        on_gpu: Use CuPy (if available) for GPU buffer
        
    Returns:
        Window array (float32, CPU or GPU)
    """
    if on_gpu and GPU_ENABLED:
        # CuPy's hanning() doesn't support dtype parameter
        window = cp.hanning(n).astype(cp.float32)
        return window
    return np.hanning(n, dtype=np.float32)


def rfft_mag_db(
    x: np.ndarray,
    fft_size: int,
    on_gpu: bool = False,
    db_floor: float = -100.0
) -> np.ndarray:
    """Compute real FFT magnitude in dB with floor.
    
    Args:
        x: Input signal (float32, shape (CHUNK,) or (CHUNK, channels))
        fft_size: FFT size (pads with zeros if x shorter)
        on_gpu: Use CuPy GPU path if available
        db_floor: Floor for dB (values below clipped to this)
        
    Returns:
        Magnitude spectrum in dB (float32, shape (fft_size//2+1,) or per-channel)
    """
    # Handle single channel or extract first channel
    if x.ndim > 1:
        x = x[:, 0]  # Use first channel
    
    # Ensure float32
    if x.dtype != np.float32:
        x = x.astype(np.float32)
    
    if on_gpu and GPU_ENABLED:
        # GPU path: CuPy
        x_gpu = cp.asarray(x)
        
        # Zero-pad to fft_size
        if len(x_gpu) < fft_size:
            x_gpu = cp.pad(x_gpu, (0, fft_size - len(x_gpu)), mode='constant')
        
        # Apply Hann window
        window = hann_window(fft_size, on_gpu=True)
        x_gpu = x_gpu[:fft_size] * window
        
        # FFT
        y = cp.fft.rfft(x_gpu)
        mag = cp.abs(y)
        
        # Convert to dB (prevent log(0) with epsilon)
        eps = 1e-12
        mag_db = 20.0 * cp.log10(cp.maximum(mag, eps))
        mag_db = cp.maximum(mag_db, db_floor)
        
        # Move to CPU for plotting
        return cp.asnumpy(mag_db).astype(np.float32)
    
    else:
        # CPU path: NumPy
        x_padded = np.pad(x, (0, max(0, fft_size - len(x))), mode='constant')
        x_padded = x_padded[:fft_size]
        
        # Apply Hann window
        window = hann_window(fft_size, on_gpu=False)
        x_windowed = x_padded * window
        
        # FFT
        y = np.fft.rfft(x_windowed)
        mag = np.abs(y)
        
        # Convert to dB
        eps = 1e-12
        mag_db = 20.0 * np.log10(np.maximum(mag, eps))
        mag_db = np.maximum(mag_db, db_floor)
        
        return mag_db.astype(np.float32)


def rfftfreq(fft_size: int, samplerate: int) -> np.ndarray:
    """Frequency axis for real FFT output.
    
    Args:
        fft_size: FFT size
        samplerate: Sample rate in Hz
        
    Returns:
        Frequency array (Hz) for rfft output (length fft_size//2+1)
    """
    return np.fft.rfftfreq(fft_size, d=1.0 / samplerate).astype(np.float32)
