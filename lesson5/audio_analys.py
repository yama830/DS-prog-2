import wave
import pyaudio
import whisper

frames, pa = [], pyaudio.PyAudio()
stream = pa.open(format=pyaudio.paInt16, channels=1,rate=16000,input=True,frames_per_buffer=512)

print("録音中.... Crtl + Cで停止")

try:
    while True: 
        frames.append(stream.read(512))
except KeyboardInterrupt:
    pass

with wave.open("rec.wav","wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(16000)
    wf.writeframes(b"".join(frames))


print(whisper.load_model("base").transcribe("rec.wav",language="ja")["text"])