import yt_dlp
import asyncio

class Streamer:
    def __init__(self):
        # Optimized options for speed
        self.ydl_opts = {
            'format': 'bestaudio/best',
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'nocheckcertificate': True, # Faster, strict security not needed for this
            'geolocation_bypass': True,
            'ignoreerrors': True,
        }

    async def get_stream_url(self, video_url: str) -> str:
        """
        Extracts the direct audio stream URL from a YouTube video URL.
        """
        loop = asyncio.get_event_loop()
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = await loop.run_in_executor(None, lambda: ydl.extract_info(video_url, download=False))
                return info.get('url')
        except Exception as e:
            print(f"Error extracting stream: {e}")
            return None

    async def get_video_info(self, video_url: str) -> dict:
        """
        Extracts metadata (title, thumbnail, duration) without getting the stream URL.
        """
        loop = asyncio.get_event_loop()
        try:
            with yt_dlp.YoutubeDL(self.ydl_opts) as ydl:
                info = await loop.run_in_executor(None, lambda: ydl.extract_info(video_url, download=False))
                return {
                    'title': info.get('title'),
                    'thumbnail': info.get('thumbnail'),
                    'duration': info.get('duration'),
                    'author': info.get('uploader'),
                    'id': info.get('id')
                }
        except Exception as e:
            print(f"Error extracting info: {e}")
            return None
