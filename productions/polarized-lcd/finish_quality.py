"""Assemble the revised renders with the original subtitles and audio mix."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from mechanical_video_next.episode import compose_ffmpeg


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work/polarized-lcd"
OUTPUT = ROOT / "output/polarized-lcd"
QUALITY = WORK / "quality"
TITLE = "偏光墨镜一转，屏幕上的字去哪了"
ORIGINAL = OUTPUT / f"{TITLE}-candidate.mp4"
FINAL = OUTPUT / f"{TITLE}-画质优化-1080p.mp4"


def ffmpeg(*arguments):
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", "-y", *arguments],
        check=True,
    )


def probe(path, *arguments):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", *arguments, "-of", "json", path]
    ))


def audio_packets(path):
    return probe(
        path, "-select_streams", "a:0", "-show_packets", "-show_data_hash", "sha256",
        "-show_entries", "packet=pts,dts,duration,data_hash:packet_side_data",
    )["packets"]


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def encode_shot(index, count):
    frames = QUALITY / "frames" / f"shot-{index}"
    for frame in range(count):
        path = frames / f"{frame:05d}.png"
        if not path.is_file():
            raise FileNotFoundError(path)
    clip = QUALITY / f"shot-{index}.mp4"
    staged = clip.with_suffix(".partial.mp4")
    ffmpeg(
        "-framerate", "30", "-threads", "3", "-i", frames / "%05d.png",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-frames:v", str(count), "-an", "-c:v", "libx264", "-preset", "ultrafast",
        "-crf", "0", "-threads", "4",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_range", "tv",
        "-color_trc", "iec61966-2-1", staged,
    )
    staged.replace(clip)
    print(f"Encoded shot {index} ({count} frames)", flush=True)
    return clip


def mux(picture, destination):
    ffmpeg(
        "-i", picture, "-i", ORIGINAL, "-map", "0:v:0", "-map", "1:a:0", "-c", "copy",
        "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=13:"
        "matrix_coefficients=1:video_full_range_flag=0",
        "-colorspace", "bt709", "-color_trc", "iec61966-2-1", "-color_primaries", "bt709",
        "-color_range", "tv", "-movflags", "+faststart+write_colr", destination,
    )


def validate(candidate, count):
    ffmpeg("-i", candidate, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
    streams = probe(candidate, "-show_streams")["streams"]
    video, audio = streams
    expected = {
        "codec_name": "h264", "width": 1920, "height": 1080, "pix_fmt": "yuv420p",
        "avg_frame_rate": "30/1", "nb_frames": str(count), "color_range": "tv",
        "color_space": "bt709", "color_primaries": "bt709", "color_transfer": "iec61966-2-1",
    }
    if any(video[key] != value for key, value in expected.items()):
        raise ValueError(f"Unexpected picture format: {video}")
    if (audio["codec_name"], audio["sample_rate"], audio["channels"]) != ("aac", "48000", 2):
        raise ValueError(f"Unexpected audio format: {audio}")
    original_streams = probe(ORIGINAL, "-show_streams")["streams"]
    for revised, original in zip(streams, original_streams, strict=True):
        if any(revised[key] != original[key] for key in ("duration", "start_time", "nb_frames")):
            raise ValueError("Stream timing differs from the original")
    packets = audio_packets(ORIGINAL)
    if packets != audio_packets(candidate):
        raise ValueError("AAC payloads or packet timing differ from the original")
    return {"streams": streams, "audio_packets_identical": len(packets), "full_decode": "PASS"}


def main():
    episode = WORK / "episode"
    edit = episode / "edit-props.json"
    props = json.loads(edit.read_text())
    counts = json.loads((episode / "timing.json").read_text())
    if [round(shot["seconds"] * 30) for shot in props["shots"]] != counts:
        raise ValueError("Rendered shots and original cuts differ")
    if sum(counts) != props["frameCount"]:
        raise ValueError("Rendered duration differs from the original edit")
    for index, (shot, count) in enumerate(zip(props["shots"], counts, strict=True)):
        shot["media"] = str(encode_shot(index, count))
    props["narrationTrack"] = str(episode / "narration.wav")
    picture = QUALITY / "picture-with-captions.mp4"
    (QUALITY / "edit-props.json").write_text(json.dumps(props, ensure_ascii=False, indent=2))
    compose_ffmpeg(props, picture, QUALITY / "compose-ffmpeg.log", preview=False, formal_crf=15)
    candidate = QUALITY / "final-verified.mp4"
    mux(picture, candidate)
    report = validate(candidate, sum(counts))
    report.update(original_sha256=digest(ORIGINAL), sha256=digest(candidate),
                  original_edit_sha256=digest(edit), subtitle_sha256=digest(ORIGINAL.with_suffix(".srt")))
    (QUALITY / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    shutil.copyfile(ORIGINAL.with_suffix(".srt"), FINAL.with_suffix(".srt"))
    candidate.replace(FINAL)
    print(f"Verified {FINAL}", flush=True)


if __name__ == "__main__":
    main()
