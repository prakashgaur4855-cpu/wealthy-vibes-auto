Render: pip install cairocffi opencv-python-headless kokoro-onnx soundfile numpy
Models (not in git): kokoro-v1.0.int8.onnx and voices-v1.0.bin from github.com/thewh1teagle/kokoro-onnx releases (tag model-files-v1.0).
Run from a work folder outside the repo:
  KOKORO_MODEL=... KOKORO_VOICES=... PYTHONPATH=<repo>/growth/renderer python <repo>/growth/renderer/v5.py still|full script.json out.mp4
"still" writes sheet5.jpg for a visual check.
