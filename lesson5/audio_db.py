import numpy as np
import pyaudio

CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

p = pyaudio.PyAudio()
stream = p.open(
    format=FORMAT,
    channels=CHANNELS,
    rate=RATE,
    input=True,
    frames_per_buffer=CHUNK,
)

try:
    print("測定中... (Ctrl+C で停止)")
    while True:
        data = stream.read(CHUNK, exception_on_overflow=False)
        samples = np.frombuffer(data, dtype=np.int16).astype(np.float64)
        rms = np.sqrt(np.mean(samples**2))
        # 16bit最大値(32768)を基準とした相対dB（0 dBFS付近が上限）
        db_fs = 20 * np.log10(max(rms, 1e-12) / 32768.0)
        print(f"\rRMS: {rms:7.1f} | Rel: {db_fs:6.1f} dBFS", end="")
except KeyboardInterrupt:
    print("\n終了しました")
finally:
    stream.stop_stream()
    stream.close()
    p.terminate()
