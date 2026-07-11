import os
import sys
import argparse
import shutil
import yt_dlp
import imageio_ffmpeg
from faster_whisper import WhisperModel

def setup_ffmpeg():
    """Locate ffmpeg and add it to PATH for yt-dlp and other dependencies."""
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_dir = os.path.dirname(ffmpeg_path)
    
    # Create an alias copy named 'ffmpeg.exe' on Windows / 'ffmpeg' on Unix
    ffmpeg_exe_name = "ffmpeg.exe" if os.name == 'nt' else "ffmpeg"
    ffmpeg_alias = os.path.join(ffmpeg_dir, ffmpeg_exe_name)
    if not os.path.exists(ffmpeg_alias):
        try:
            shutil.copy2(ffmpeg_path, ffmpeg_alias)
        except Exception as e:
            print(f"Warning: Could not create FFmpeg alias: {e}")
            
    # Inject FFmpeg directory into PATH dynamically for subprocesses
    os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ.get('PATH', '')
    return ffmpeg_path

def download_audio(url, output_mp3_path="temp_audio.mp3"):
    """Download audio from URL and extract it as mp3."""
    ffmpeg_path = setup_ffmpeg()
    
    # yt-dlp uses the base path template (without extension) as output template.
    # When extracting audio as mp3, the final file will have the .mp3 extension appended.
    base_path, _ = os.path.splitext(output_mp3_path)
    
    # Remove any existing temp audio file
    if os.path.exists(output_mp3_path):
        os.remove(output_mp3_path)
        
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': base_path,
        'ffmpeg_location': ffmpeg_path,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': False
    }
    
    print(f"Downloading audio from {url}...")
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
        
    if os.path.exists(output_mp3_path):
        print(f"\nAudio downloaded and extracted to: {output_mp3_path}\n")
        return output_mp3_path
    else:
        raise FileNotFoundError(f"Failed to extract audio: {output_mp3_path} does not exist.")

def format_time(seconds):
    """Format seconds into HH:MM:SS.xx or MM:SS.xx depending on duration."""
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{int(hours):02d}:{int(minutes):02d}:{secs:05.2f}"
    else:
        return f"{int(minutes):02d}:{secs:05.2f}"

def transcribe_audio(audio_path, model_size="tiny"):
    """Transcribe the audio using faster-whisper and output segments with timestamps."""
    print(f"Loading Whisper model '{model_size}'...")
    # Use CPU and int8 for lightweight, portable execution
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    
    print("Transcribing audio...")
    segments, info = model.transcribe(audio_path, beam_size=5)
    
    print(f"Detected language: '{info.language}' with probability {info.language_probability:.2f}\n")
    
    print("--- TRANSCRIPT START ---")
    for segment in segments:
        start_str = format_time(segment.start)
        end_str = format_time(segment.end)
        print(f"[{start_str} --> {end_str}] {segment.text}")
    print("--- TRANSCRIPT END ---")

def main():
    parser = argparse.ArgumentParser(description="Download YouTube video audio and transcribe it with timestamps.")
    parser.add_argument("url", nargs="?", help="YouTube video URL to transcribe.")
    parser.add_argument("--model", default="tiny", choices=["tiny", "base", "small", "medium", "large"], help="Whisper model size (default: tiny).")
    args = parser.parse_args()
    
    url = args.url
    if not url:
        # Fallback to interactive input if no URL is provided as CLI argument
        url = input("Enter YouTube URL: ").strip()
        if not url:
            print("Error: No URL provided.")
            sys.exit(1)
            
    temp_audio = "temp_audio.mp3"
    try:
        # 1. Download
        download_audio(url, temp_audio)
        
        # 2. Transcribe
        transcribe_audio(temp_audio, model_size=args.model)
        
    except Exception as e:
        print(f"An error occurred: {e}", file=sys.stderr)
        
    finally:
        # 3. Cleanup temp audio file
        if os.path.exists(temp_audio):
            try:
                os.remove(temp_audio)
                print(f"Cleaned up temporary file: {temp_audio}")
            except Exception as e:
                print(f"Warning: Could not remove {temp_audio}: {e}")

if __name__ == "__main__":
    main()
