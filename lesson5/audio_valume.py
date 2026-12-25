from pydub import AudioSegment

audio = AudioSegment.from_file("output.wav",format="wav")

# 音量を上げる（6db）
louder = audio + 20

# 音量を下げる（6db）
quietter = audio - 6

louder.export("output_lauder.wav",format="wav")
quietter.export("output_quietter.wav",format="wav")