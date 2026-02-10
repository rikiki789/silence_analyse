import re
import csv
import subprocess
from pathlib import Path
import imageio_ffmpeg

# Audio files to process
FILES = ["CFA006.mp3", "CFA007.mp3", "CFA008.mp3"]

# Detection parameters
MIN_SILENCE = 0.5          # seconds
NOISE_DB = -30             # dB (adjust to -25 or -20 for noisier environments)

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

silence_start_re = re.compile(r"silence_start:\s*([0-9.]+)")
silence_end_re = re.compile(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)")

for fname in FILES:
    inp = Path(fname)
    if not inp.exists():
        print(f"[SKIP] not found: {inp}")
        continue

    out_csv = Path(f"silence_{inp.stem}.csv")

    cmd = [
        ffmpeg, "-hide_banner",
        "-i", str(inp),
        "-af", f"silencedetect=noise={NOISE_DB}dB:d={MIN_SILENCE}",
        "-f", "null", "-"
    ]

    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    # Parse silencedetect output from stderr
    lines = p.stderr.splitlines()

    rows = []
    current_start = None

    for line in lines:
        m1 = silence_start_re.search(line)
        if m1:
            current_start = float(m1.group(1))
            continue

        m2 = silence_end_re.search(line)
        if m2 and current_start is not None:
            end = float(m2.group(1))
            dur = float(m2.group(2))
            rows.append((current_start, end, dur))
            current_start = None

    # Write results to CSV
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["start", "end", "duration"])
        for s, e, d in rows:
            w.writerow([f"{s:.3f}", f"{e:.3f}", f"{d:.3f}"])

    print(f"[OK] {fname} -> {out_csv}  (silences: {len(rows)})")