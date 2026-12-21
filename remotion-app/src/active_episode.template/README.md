# active_episode.template

`remotion-app/src/active_episode/` và `remotion-app/public/active_episode/` là dữ liệu của **tập đang dựng**
(`build_episode.py` ghi: scene/lipsync/beats/timings/episode.json + voice.mp3). Chúng **không nằm trong git**.

Máy mới clone repo chưa có thư mục đó, nên `build_episode.py` và `scripts/setup_tools.py` chép các file
rỗng ở đây sang để Remotion / `tsc` biên dịch được. Lần dựng đầu sẽ ghi đè bằng dữ liệu thật.
