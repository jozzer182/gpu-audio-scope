#!/usr/bin/env python
"""
validate_structure.py - Validate project structure and imports.

Run this to check that all modules can be imported and basic structure is correct.
This is a quick sanity check before running health checks.

Usage:
    python validate_structure.py
"""

import sys
import os


def validate_files():
    """Check that all required files exist."""
    required_files = [
        'audio.py',
        'dsp.py',
        'ui.py',
        'main.py',
        'requirements.txt',
        'README.md',
    ]
    
    print("Checking required files...")
    all_exist = True
    for fname in required_files:
        fpath = os.path.join(os.path.dirname(__file__), fname)
        exists = os.path.isfile(fpath)
        status = "[OK]" if exists else "[FAIL]"
        print(f"  {status} {fname}")
        if not exists:
            all_exist = False
    
    return all_exist


def validate_imports():
    """Check that modules can be imported."""
    print("\nChecking module imports (test environment)...")
    
    modules_to_check = [
        ('threading', 'Python stdlib'),
        ('queue', 'Python stdlib'),
        ('numpy', 'numpy'),
        ('pyqtgraph', 'pyqtgraph'),
        ('PyQt6', 'PyQt6'),
    ]
    
    all_ok = True
    for module_name, display_name in modules_to_check:
        try:
            __import__(module_name)
            print(f"  [OK]   {display_name}")
        except ImportError as e:
            print(f"  [ERR]  {display_name}: {e}")
            all_ok = False
    
    # CuPy is optional
    try:
        __import__('cupy')
        print(f"  [OK]   cupy (GPU support enabled)")
    except ImportError:
        print(f"  [OPT]  cupy (optional - will use NumPy fallback)")
    
    # soundcard requires special handling on Windows
    try:
        __import__('soundcard')
        print(f"  [OK]   soundcard")
    except ImportError as e:
        print(f"  [ERR]  soundcard: {e}")
        all_ok = False
    
    return all_ok


def check_constants():
    """Verify main.py constants."""
    print("\nChecking main.py constants...")
    try:
        with open('main.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        required_constants = [
            'SR = 48000',
            'CHUNK = 2048',
            'FFT_SIZE = 4096',
            'WAVE_VISIBLE_SEC = 0.25',
            'DB_FLOOR = -100.0',
            'UI_FPS = 60',
            'CHANNEL = 0',
        ]
        
        all_ok = True
        for const in required_constants:
            if const in content:
                print(f"  [OK]   {const}")
            else:
                print(f"  [ERR]  {const} not found")
                all_ok = False
        
        return all_ok
    except Exception as e:
        print(f"  ✗ Error checking constants: {e}")
        return False


def check_audio_py():
    """Verify audio.py structure."""
    print("\nChecking audio.py structure...")
    try:
        with open('audio.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        required = [
            'class AudioCapture',
            'def __init__',
            'def start',
            'def stop',
            'def _record_loop',
            'queue.Queue',
            'sc.default_speaker',
            'sc.get_microphone',
            'include_loopback=True',
        ]
        
        all_ok = True
        for req in required:
            if req in content:
                print(f"  [OK]   {req}")
            else:
                print(f"  [ERR]  {req} not found")
                all_ok = False
        
        return all_ok
    except Exception as e:
        print(f"  [ERR]  Error checking audio.py: {e}")
        return False


def check_dsp_py():
    """Verify dsp.py structure."""
    print("\nChecking dsp.py structure...")
    try:
        with open('dsp.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        required = [
            'GPU_ENABLED',
            'def hann_window',
            'def rfft_mag_db',
            'def rfftfreq',
            'import cupy',
            'import numpy',
            'cp.fft.rfft',
            'np.fft.rfft',
            'db_floor',
        ]
        
        all_ok = True
        for req in required:
            if req in content:
                print(f"  [OK]   {req}")
            else:
                print(f"  [ERR]  {req} not found")
                all_ok = False
        
        return all_ok
    except Exception as e:
        print(f"  [ERR]  Error checking dsp.py: {e}")
        return False


def check_ui_py():
    """Verify ui.py structure."""
    print("\nChecking ui.py structure...")
    try:
        with open('ui.py', 'r', encoding='utf-8') as f:
            content = f.read()
        
        required = [
            'class AudioVisualizer',
            'def setup_ui',
            'def update_plots',
            'def closeEvent',
            'pg.PlotWidget',
            'QTimer',
            'queue.get_nowait',
            'rfft_mag_db',
            'rfftfreq',
        ]
        
        all_ok = True
        for req in required:
            if req in content:
                print(f"  [OK]   {req}")
            else:
                print(f"  [ERR]  {req} not found")
                all_ok = False
        
        return all_ok
    except Exception as e:
        print(f"  [ERR]  Error checking ui.py: {e}")
        return False


def check_readme():
    """Verify README.md has health checks."""
    print("\nChecking README.md health checks...")
    try:
        with open('README.md', 'r', encoding='utf-8') as f:
            content = f.read()
        
        required_sections = [
            '### 1. Verify venv and Packages',
            '### 2. Safe Beep Test',
            '### 3. Loopback Sanity Check',
            '### 4. GPU FFT Quick Check',
            'Running the Visualizer',
            'PowerShell',
            'python -c',
            'import soundcard',
            'import cupy',
        ]
        
        all_ok = True
        for section in required_sections:
            if section in content:
                print(f"  [OK]   {section}")
            else:
                print(f"  [ERR]  {section} not found")
                all_ok = False
        
        return all_ok
    except Exception as e:
        print(f"  [ERR]  Error checking README.md: {e}")
        return False


def main():
    """Run all validation checks."""
    print("=" * 60)
    print("GPU-Audio-Scope Project Structure Validation")
    print("=" * 60)
    print()
    
    checks = [
        ("Files", validate_files),
        ("Constants", check_constants),
        ("audio.py", check_audio_py),
        ("dsp.py", check_dsp_py),
        ("ui.py", check_ui_py),
        ("README.md", check_readme),
    ]
    
    results = {}
    for name, check_func in checks:
        results[name] = check_func()
        print()
    
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    for name, result in results.items():
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status}: {name}")
    
    all_pass = all(results.values())
    
    print()
    if all_pass:
        print("[OK] All validation checks passed!")
        print()
        print("Next steps:")
        print("  1. Activate venv: .venv\\Scripts\\Activate.ps1")
        print("  2. Install deps: pip install -r requirements.txt")
        print("  3. Run health checks from README.md")
        print("  4. Run app: python main.py")
        return 0
    else:
        print("[ERR] Some validation checks failed!")
        print("Please review the errors above.")
        return 1


if __name__ == '__main__':
    sys.exit(main())
