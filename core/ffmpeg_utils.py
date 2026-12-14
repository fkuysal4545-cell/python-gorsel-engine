from pathlib import Path

def get_ffmpeg_exe():
    try:
        import imageio_ffmpeg
        path=imageio_ffmpeg.get_ffmpeg_exe()
        if path and Path(path).is_file():
            return path
    except Exception:
        pass
    import shutil
    return shutil.which("ffmpeg")
