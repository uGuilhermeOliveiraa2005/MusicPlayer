import os
from supabase import create_client, Client
import webbrowser
import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import asyncio

# Callback handling for Desktop OAuth
AUTH_PORT = 4321
REDIRECT_URI = f"http://localhost:{AUTH_PORT}/callback"

class AuthHandler(BaseHTTPRequestHandler):
    code = None
    
    def do_GET(self):
        # Parse query params
        parsed = urlparse(self.path)
        if parsed.path == "/callback":
            params = parse_qs(parsed.query)
            if 'code' in params:
                AuthHandler.code = params['code'][0]
                
                # Send success response to browser
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write(b"<h1>Login Successful!</h1><p>You can close this tab and return to the app.</p><script>window.close()</script>")
            else:
                self.send_error(400, "Missing code parameter")
        else:
            self.send_error(404, "Not Found")
    
    def log_message(self, format, *args):
        pass # Silence logs

class DatabaseManager:
    def __init__(self, url: str, key: str):
        self.url = url
        self.key = key
        self.client: Client = create_client(url, key)
        self.user = None

    def get_user(self):
        return self.client.auth.get_user()

    async def sign_out(self):
        await self.client.auth.sign_out()
        self.user = None

    def is_logged_in(self):
        return self.client.auth.get_session() is not None

    async def login_with_google(self):
        """
        Initiates Google OAuth flow using PKCE.
        Spins up a local server to catch the redirect code.
        """
        # 1. Start local server to listen for callback
        AuthHandler.code = None
        server = HTTPServer(('localhost', AUTH_PORT), AuthHandler)
        server_thread = threading.Thread(target=server.serve_forever)
        server_thread.daemon = True
        server_thread.start()

        try:
            # 2. Get OAuth URL from Supabase
            # We use 'signInWithOAuth' and specify query params if needed
            # IMPORTANT: For Desktop flow to work nicely with PKCE, we rely on Supabase handling the exchange
            # or we manually handle the flow if supabase-py supports it directly.
            
            # The python SDK sign_in_with_oauth returns a URL string usually? 
            # Or updates internal state? 
            # Actually currently supabase-py sign_in_with_oauth returns `OAuhResponse` (provider, url).
            
            res = self.client.auth.sign_in_with_oauth({
                "provider": "google",
                "options": {
                    "redirect_to": REDIRECT_URI,
                }
            })
            
            if not res.url:
                raise Exception("Failed to get Auth URL")

            print(f"Opening Auth URL: {res.url}")
            webbrowser.open(res.url)

            # 3. Wait for code (Poll or Blocking)
            # Since server is in thread, we loop here waiting for code
            for _ in range(60): # 60 seconds timeout
                if AuthHandler.code:
                    break
                await asyncio.sleep(1)
            
            if not AuthHandler.code:
                raise Exception("Login timed out or no code received")

            # 4. Exchange code for session
            print(f"Exchanging code: {AuthHandler.code}...")
            # Supabase Python SDK: exchange_code_for_session
            session = self.client.auth.exchange_code_for_session({
                "auth_code": AuthHandler.code
            })
            
            self.user = session.user
            print(f"Logged in as: {self.user.email}")
            return self.user

        except Exception as e:
            print(f"Login failed: {e}")
            return None
        finally:
            # server.shutdown() blocks the calling thread (event loop) until the server loop stops.
            # We run it in a separate thread so we don't freeze the UI/Async loop.
            threading.Thread(target=server.shutdown, daemon=True).start()

    # --- Data Methods ---
    
    async def get_liked_tracks(self):
        if not self.is_logged_in(): return []
        try:
            user = self.client.auth.get_user().user
            res = self.client.table('saved_tracks').select('*').eq('user_id', user.id).execute()
            # Convert DB rows back to track dicts
            tracks = [item['track_data'] for item in res.data]
            return tracks
        except Exception as e:
            print(f"Error fetching liked: {e}")
            return []

    async def toggle_like(self, track: dict):
        if not self.is_logged_in(): return False
        
        try:
            user = self.client.auth.get_user().user
            user_id = user.id
            track_id = track.get('id')
            
            # Check if exists
            res = self.client.table('saved_tracks').select('id').eq('user_id', user_id).eq('track_data->>id', track_id).execute()
            
            if res.data:
                # Unlike
                self.client.table('saved_tracks').delete().eq('id', res.data[0]['id']).execute()
                print("Track unliked")
                return False
            else:
                # Like
                self.client.table('saved_tracks').insert({
                    'user_id': user_id,
                    'track_data': track
                }).execute()
                print("Track liked")
                return True
        except Exception as e:
            print(f"Toggle like error: {e}")
            return False

    async def is_liked(self, track_id: str):
        if not self.is_logged_in(): return False
        try:
            user = self.client.auth.get_user().user
            res = self.client.table('saved_tracks').select('id', count='exact').eq('user_id', user.id).eq('track_data->>id', track_id).execute()
            return len(res.data) > 0
        except Exception as e:
            return False
