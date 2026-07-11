import os
import yt_dlp
# pyrefly: ignore [missing-import]
import imageio_ffmpeg

def test_download():
    # Get precompiled ffmpeg executable path from imageio-ffmpeg
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_dir = os.path.dirname(ffmpeg_path)
    
    # Create an alias copy named 'ffmpeg.exe' so external commands can find it as 'ffmpeg'
    ffmpeg_exe_name = "ffmpeg.exe" if os.name == 'nt' else "ffmpeg"
    ffmpeg_alias = os.path.join(ffmpeg_dir, ffmpeg_exe_name)
    if not os.path.exists(ffmpeg_alias):
        import shutil
        shutil.copy2(ffmpeg_path, ffmpeg_alias)
        print(f"Created FFmpeg alias: {ffmpeg_alias}")
    
    # Inject FFmpeg directory into PATH dynamically for subprocesses
    os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ.get('PATH', '')
    
    print(f"FFmpeg binary path found: {ffmpeg_path}")
    print(f"FFmpeg directory added to PATH: {ffmpeg_dir}")
    print(f"FFmpeg binary exists: {os.path.exists(ffmpeg_path)}")
    
    # Test video URL
    url = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
    
    output_filename = "test_download.mp4"
    if os.path.exists(output_filename):
        os.remove(output_filename)
        
    print("Attempting to download a 5-second segment of the video...")
    
    # Configure yt-dlp to download only seconds 10 to 15 of the video (720p max to speed up download and avoid AV1 transcoding)
    ydl_opts = {
        'format': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best',
        'outtmpl': output_filename,
        'ffmpeg_location': ffmpeg_path,
        'download_ranges': lambda info_dict, ydl: [{
            'start_time': 10,
            'end_time': 15,
            'title': 'test_segment'
        }],
        'force_keyframes_at_cuts': True,
        'quiet': False
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        if os.path.exists(output_filename):
            print(f"Success! Video downloaded to {output_filename}")
            print(f"File size: {os.path.getsize(output_filename)} bytes")
        else:
            print("Failed: Video file was not created.")
    except Exception as e:
        print(f"An error occurred during download: {e}")

if __name__ == "__main__":
    test_download()
