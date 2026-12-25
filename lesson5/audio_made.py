import pyttsx3

engine = pyttsx3.init()

engine.setProperty("rate",150)
engine.setProperty("volume",0.9)
engine.say("こんにちは、Pythonで音声を読み上げています")

engine.runAndWait()