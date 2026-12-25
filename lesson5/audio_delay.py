from pedalboard import Pedalboard, Reverb, Delay
from pedalboard.io import AudioFile

# 1. エフェクターを設定
board = Pedalboard([
    Delay(
        delay_seconds=0.35, # 音が遅れて帰ってくる時間（秒）
        feedback=0.4,       # 反響とが繰り返される強さ（0.0~1.0）
        mix=0.35            # 原音とエコー音のバランス（0.0~1.0)
    ),
    #Reverb(
    #    room_size = 0.75, # 部屋の広さ（0.0~1.0）
    #    damping=0.5,      # 高音域の減衰（0.0~1.0）
    #    wet_level=0.33,   # リバーブオン（エフェクト音）の音量（0.0~1.0）
    #    dry_level=0.4,    # 原音の音量（0.0~1.0）
    #    width=1.0, # ステレオの広がり（0.0~1.0）
    #    freeze_mode=0.0  # 1.0にすると残響が無限に続く
    #)
])

# 2. WAVファイルを読み込み、エフェクトを適用して保存
with AudioFile("output_lauder.wav") as f:
    audio = f.read(f.frames)
    samplerate = f.samplerate

# 3. エフェクト処理を実行
effected = board(audio,samplerate)

# 結果を新しいWAVファイルに保存

with AudioFile("delay_output.wav","w",samplerate,effected.shape[0]) as f:
    f.write(effected)
