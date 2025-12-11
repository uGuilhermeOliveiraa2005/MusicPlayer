from yt_dlp import YoutubeDL
import asyncio

class Resolver:
    def __init__(self):
        self.ydl_opts_search = {
            'format': 'bestaudio/best',
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'default_search': 'ytsearch1',
            'nocheckcertificate': True,
        }

    async def resolve_query(self, query: str) -> dict:
        """
        Resolves a search query or link to a YouTube video info.
        """
        loop = asyncio.get_event_loop()
        try:
            with YoutubeDL(self.ydl_opts_search) as ydl:
                info = await loop.run_in_executor(None, lambda: ydl.extract_info(query, download=False))
                
                # yt-dlp returns a list of entries for search queries
                if 'entries' in info:
                    if not info['entries']:
                        return None
                    info = info['entries'][0]
                
                return {
                    'title': info.get('title'),
                    'thumbnail': info.get('thumbnail'),
                    'duration': info.get('duration'),
                    'author': info.get('uploader'),
                    'url': info.get('webpage_url'), # The YouTube URL
                    'stream_url': info.get('url'),   # The actual media stream
                    'id': info.get('id')
                }
        except Exception as e:
            print(f"Error resolving query: {e}")
            return None
