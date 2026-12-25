import wave
import sys

import pyaudio

CHUNK = 1024

filepath = './output.wav'

with wave.open(filepath,'rb') as wf:
    #PyAudioをインスタンス化し、PortAudio Systemリソースを初期化する（1)
    p = pyaudio.PyAudio()

    #ストリームを開く
    stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                    channels=wf.getnchannels(),
                    rate=wf.getframerate(),
                    output=True)

    # WAVEファイルのサンプルを再生する（3)
    while len(data := wf.readframes(CHUNK)):
        stream.write(data)

    stream.close()

    p.terminate()