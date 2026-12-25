import pyttsx3
from pydub import AudioSegment
import os

engine = pyttsx3.init()
voices = engine.getProperty("voices")

# 利用可能な声の一覧を表示
for i,v in enumerate(voices):
    if "日本語" in v.name:
        print(i,v.name,v.id,v.languages)

engine.setProperty("rate",150)
engine.setProperty("volume",0.9)
engine.setProperty("voice",voices[61].id)

#engine.say("こんにちは、Pythonで音声を読み上げています")
text = "こんにちは、Pythonで音声を読み上げています。"

engine.save_to_file(text,"texttospeech.aiff")
engine.runAndWait()

sound = AudioSegment.from_file("texttospeech.aiff",format="aiff")
sound.export("texttospeech.wav",format="wav")

if os.path.exists("texttospeech.aiff"):
    os.remove("texttospeech.aiff")

