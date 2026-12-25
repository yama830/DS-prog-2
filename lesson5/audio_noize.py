from pydub import AudioSegment
from pydub.effects import low_pass_filter,high_pass_filter
import pyaudio

audio = AudioSegment.from_file('output_lauder.wav')

# 切り出し（ミリ秒）
#segment = audio[1000:3000] + 3.0
segment = audio.fade_in(300).fade_out(500)

# フィルタリング（例：こもった音、低音カット）
filtered = high_pass_filter(segment,300)
filtered = low_pass_filter(filtered,3000)

out = filtered

out.export("output2.wav",format="wav")