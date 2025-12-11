import flet as ft
from .streamer import Streamer
from .resolver import Resolver
import vlc
import time
import threading
import asyncio

class PlayerManager:
    def __init__(self, page: ft.Page = None):
        self.page = page
        self.streamer = Streamer()
        self.resolver = Resolver()
        self.loop = asyncio.get_event_loop() # Capture the main loop
        
        # VLC Setup
        # We need a VLC instance. 
        # Note: Users need VLC installed on their OS (Window/Mac/Linux) for this to work.
        self.vlc_instance = vlc.Instance()
        self.player = self.vlc_instance.media_player_new()
        self.events = self.player.event_manager()
        self.events.event_attach(vlc.EventType.MediaPlayerEndReached, self.on_end_reached)
        self.events.event_attach(vlc.EventType.MediaPlayerEncounteredError, self.on_error)
        
        self.queue = []
        self.current_track = None
        self.is_playing = False
        
        # Callbacks
        self.on_track_change = None
        self.on_queue_change = None
        
        # Polling loop for UI updates if needed (volume, etc) or event bridging
        # For now relying on VLC events.

    def set_page(self, page: ft.Page):
        self.page = page
        # No overlay needed for VLC, it has no visual component here (audio only)

    def on_end_reached(self, event):
        print("Track finished (VLC event).")
        # VLC events run in a separate C-thread. We need to thread-safe call the loop.
        # Fire-and-forget the next track
        self._trigger_next_safe()

    def on_error(self, event):
        print("VLC Encountered Error.")
        self._trigger_next_safe()

    def _trigger_next_safe(self):
        # Bridge to async world using the main captured loop
        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self.play_next(), self.loop)
        else:
            print("Main loop is dead, cannot trigger next track.")

    async def add_to_queue(self, query: str):
        print(f"Adding to queue: {query}")
        track = await self.resolver.resolve_query(query)
        if track:
            self.queue.append(track)
            if self.on_queue_change:
                self.on_queue_change()
            
            if not self.current_track and not self.is_playing:
                await self.play_next()
        return track

    async def play_next(self):
        if not self.queue:
            # self.current_track = None # Keep the track loaded so we can replay/seek back
            self.is_playing = False
            return

        next_track = self.queue.pop(0)
        await self.play_track(next_track)
        
        if self.on_queue_change:
            self.on_queue_change()

    async def play_track(self, track: dict):
        self.current_track = track
        if self.on_track_change:
            if asyncio.iscoroutinefunction(self.on_track_change):
                await self.on_track_change(track)
            else:
                self.on_track_change(track)

        play_url = track.get('stream_url')
        
        # Only fetch if we DON'T have a stream url, or if we suspect it's stale (not implemented yet)
        # The resolver typically returns a fresh stream_url for search results.
        if not play_url and track.get('url'):
            real_stream_url = await self.streamer.get_stream_url(track['url'])
            if real_stream_url:
                play_url = real_stream_url
        
        if play_url:
            print(f"DEBUG: VLC Playing URL: {play_url}")
            
            # Stop previous
            if self.player.is_playing():
                self.player.stop()

            # Create new media
            media = self.vlc_instance.media_new(play_url)
            self.player.set_media(media)
            self.player.play()
            
            self.is_playing = True
        else:
            print("Failed to get stream URL")
            await self.play_next()

    def pause(self):
        self.player.pause()
        self.is_playing = False

    def resume(self):
        self.player.play()
        self.is_playing = True
    
    def set_volume(self, volume: float):
        # VLC volume is 0-100
        vol_int = int(volume * 100)
        self.player.audio_set_volume(vol_int)

    def get_time(self):
        """Returns current playback time in milliseconds"""
        return self.player.get_time()

    def get_length(self):
        """Returns total track length in milliseconds"""
        return self.player.get_length()

    def set_time(self, time_ms: int):
        """Seeks to specific time in milliseconds"""
        state = self.player.get_state()
        
        # If dead, we must revive
        if state in [vlc.State.Ended, vlc.State.Stopped, vlc.State.Error]: 
             print(f"DEBUG: Recovering from {state} for seek.")
             self.player.stop() # Reset internal state
             self.player.play()
             self.is_playing = True
             
             # Retry seek logic to catch the player when it's ready
             def graceful_seek():
                 # Try 3 times
                 for delay in [0.2, 0.5, 1.0]:
                     time.sleep(delay)
                     if self.player.is_playing():
                         self.player.set_time(time_ms)
                         print(f"DEBUG: Seek applied at {delay}s")
                         return
                 # Final attempt
                 self.player.set_time(time_ms)
                 
             threading.Thread(target=graceful_seek, daemon=True).start()
        else:
            self.player.set_time(time_ms)
    
    def is_active(self):
        """Checks if player is essentially playing"""
        return self.player.is_playing() == 1
