#!/usr/bin/env python3
"""
Video Morning Automation Script
- Scans video collection from local WatchOften folder
- Picks a random video
- Extracts audio and transcribes it
- Summarizes the transcript
- Saves transcript for reference
- Sends notification via Nextcloud Talk using OCS v2 API
"""

import os
import random
import subprocess
import tempfile
import json
import requests
from datetime import datetime

# Try to load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # Loads variables from .env file into os.environ
except ImportError:
    print("Warning: python-dotenv not installed. Install with: pip install python-dotenv")
    print("Credentials will be read from environment variables only.")

# Configuration
VIDEO_COLLECTION_PATH = r"D:\AI Automations\WatchOften_Project\watch-often_videos"
NEXTCLOUD_URL = os.getenv("NEXTCLOUD_URL", "https://drive.mattisoncentral.com")
NEXTCLOUD_USERNAME = os.getenv("NEXTCLOUD_USERNAME", "")
NEXTCLOUD_PASSWORD = os.getenv("NEXTCLOUD_PASSWORD", "")
NEXTCLOUD_TOKEN = os.getenv("NEXTCLOUD_TOKEN", "")  # Optional: Personal Access Token
SUMMARY_LENGTH = 0  # 0 means no truncation - send full summary
SCRATCHPAD_PATH = "/tmp"

# Target channel configuration
TARGET_CHANNEL_NAME = "Morning Inspiration"
TARGET_CHANNEL_TOKEN = "yc3yhi99"

# Enable debug logging (set NEXTCLOUD_DEBUG=1 in .env to enable)
NEXTCLOUD_DEBUG = os.getenv("NEXTCLOUD_DEBUG", "0") == "1"

def find_all_videos(collection_path):
    """Find all MP4 video files in the collection."""
    videos = []
    for channel_dir in os.listdir(collection_path):
        channel_path = os.path.join(collection_path, channel_dir)
        watch_often_path = os.path.join(channel_path, "watch-often")
        if os.path.isdir(watch_often_path):
            for video_file in os.listdir(watch_often_path):
                if video_file.endswith(".mp4"):
                    videos.append({
                        "path": os.path.join(watch_often_path, video_file),
                        "channel": channel_dir,
                        "filename": video_file
                    })
    return videos

def extract_audio(video_path, output_path):
    """Extract audio from video using ffmpeg."""
    if NEXTCLOUD_DEBUG:
        print(f"DEBUG: Extracting audio from {video_path}")
    
    result = subprocess.run([
        "ffmpeg", "-y", "-i", video_path, "-acodec", "pcm_s16le", output_path
    ], capture_output=True, text=True)
    if result.returncode != 0:
        print("FFmpeg error: " + result.stderr)
        raise Exception("FFmpeg failed: " + result.stderr)
    if NEXTCLOUD_DEBUG:
        print(f"DEBUG: Audio extraction completed to {output_path}")

def transcribe_audio(audio_path, output_path):
    """Transcribe audio using whisper Python API."""
    if NEXTCLOUD_DEBUG:
        print(f"DEBUG: Transcribing audio from {audio_path}")
    
    import whisper
    model = whisper.load_model('base')
    result = model.transcribe(audio_path)
    transcript = result["text"]
    
    # Save transcript to file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(transcript)
    
    if NEXTCLOUD_DEBUG:
        print(f"DEBUG: Transcript saved to {output_path} ({len(transcript)} chars)")
    
    return transcript

def load_transcript(output_path):
    """Load transcription from whisper output."""
    with open(output_path, 'r', encoding='utf-8') as f:
        return f.read()

def summarize_text(text, max_length=0):
    """Summarize text using a simple approach. If max_length=0, return full text."""
    if max_length == 0:
        return text
    sentences = text.split('. ')
    if len(sentences) > 1:
        summary = ' '.join(sentences[:3]) + '.'
    else:
        summary = text
    return summary[:max_length] + "..." if len(summary) > max_length else summary

def send_nextcloud_message(channel=None, message=None, username=None):
    """Send a message to Nextcloud Talk using OCS v2 API."""
    if not NEXTCLOUD_URL or not NEXTCLOUD_USERNAME:
        print("NEXTCLOUD_URL and NEXTCLOUD_USERNAME not set. Skipping Nextcloud notification.")
        return False
    
    # Build OCS v2 API URL for Chat (correct endpoint per Nextcloud docs)
    api_url = f"{NEXTCLOUD_URL.rstrip('/')}/ocs/v2.php/apps/spreed/api/v1/chat/{channel}"
    
    if NEXTCLOUD_DEBUG:
        print(f"DEBUG: Nextcloud OCS v2 URL: {api_url}")
        print(f"DEBUG: Channel: {channel or TARGET_CHANNEL_NAME} (Token: {TARGET_CHANNEL_TOKEN})")
        print(f"DEBUG: Username: {username}")
        print(f"DEBUG: Using token auth: {bool(NEXTCLOUD_TOKEN)}")
    
    # Prepare authentication
    if NEXTCLOUD_TOKEN:
        headers = {
            "Authorization": f"Bearer {NEXTCLOUD_TOKEN}",
            "Accept": "application/json",
            "OCS-APIRequest": "true"
        }
        payload = {
            "message": message,
            "referenceId": str(__import__('secrets').token_hex(16))
        }
    else:
        # Basic auth with OCS v2 headers
        import base64
        auth_string = f"{NEXTCLOUD_USERNAME}:{NEXTCLOUD_PASSWORD}"
        auth_header = base64.b64encode(auth_string.encode()).decode()
        headers = {
            "Authorization": f"Basic {auth_header}",
            "Accept": "application/json",
            "OCS-APIRequest": "true"
        }
        payload = {
            "message": message,
            "referenceId": str(__import__('secrets').token_hex(16))
        }
    
    try:
        print(f"DEBUG: Sending POST to {api_url}")
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)
        
        if response.status_code in [200, 201]:
            if NEXTCLOUD_DEBUG:
                print(f"DEBUG: Nextcloud response: {response.text}")
            print("Message sent to Nextcloud successfully!")
            return True
        else:
            if NEXTCLOUD_DEBUG:
                print(f"DEBUG: Nextcloud response code: {response.status_code}")
                print(f"DEBUG: Nextcloud response body: {response.text}")
            
            # Handle 412 Precondition Failed error specifically
            if response.status_code == 412:
                print("ERROR: 412 Precondition Failed. Possible causes:")
                print("  - Missing 'Accept: application/json' header")
                print("  - Missing 'OCS-APIRequest: true' header")
                print("  - Invalid JSON body")
                print("  - Invalid request parameters")
                print("  - Channel may not exist or token may be invalid")
            else:
                print(f"Failed to send Nextcloud message: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        if NEXTCLOUD_DEBUG:
            print(f"DEBUG: Error details: {e}")
        print(f"Error sending Nextcloud message: {e}")
        return False

def run_video_automation():
    """Run the complete video automation pipeline."""
    print("Starting video automation...")
    
    # Find all videos
    videos = find_all_videos(VIDEO_COLLECTION_PATH)
    print(f"Found {len(videos)} videos in collection")
    
    if not videos:
        print("No videos found!")
        return
    
    # Pick a random video
    selected_video = random.choice(videos)
    print(f"Selected video: {selected_video['filename']} from {selected_video['channel']}")
    
    # Create temp directory for processing
    temp_dir = tempfile.mkdtemp(prefix="video_auto_")
    video_path = os.path.join(temp_dir, "video.mp4")
    audio_path = os.path.join(temp_dir, "audio.wav")
    transcript_path = os.path.join(temp_dir, "transcript.txt")
    
    try:
        # Extract audio
        print("Extracting audio...")
        extract_audio(selected_video['path'], audio_path)
        
        # Transcribe audio
        print("Transcribing audio...")
        transcript = transcribe_audio(audio_path, transcript_path)
        
        # Load transcript
        transcript = load_transcript(transcript_path)
        print(f"Transcript length: {len(transcript)} characters")
        
        # Summarize (full summary now - no truncation)
        summary = summarize_text(transcript, max_length=0)
        
        # Save transcript to scratchpad for reference
        transcript_file = os.path.join(SCRATCHPAD_PATH, "video_transcript.txt")
        with open(transcript_file, 'w') as f:
            f.write(transcript)
        
        # Save selected video info
        video_info = os.path.join(SCRATCHPAD_PATH, "video_info.txt")
        with open(video_info, 'w') as f:
            f.write(f"Channel: {selected_video['channel']}\n")
            f.write(f"Filename: {selected_video['filename']}\n")
            f.write(f"Path: {selected_video['path']}\n")
            f.write(f"Summary: {summary}\n")
        
        # Prepare message content (no channel/filename)
        message_content = (
            f"🎥 **Video of the Day**\n\n"
            f"📝 **Summary:**\n{summary}\n\n"
            f"📂 **Video Path:** {selected_video['path']}"
        )
        
        # Send notification to Nextcloud Talk using target channel
        print(f"\n--- Sending message to target channel: {TARGET_CHANNEL_NAME} (token: {TARGET_CHANNEL_TOKEN}) ---")
        send_nextcloud_message(
            channel=TARGET_CHANNEL_TOKEN,
            message=message_content,
            username=NEXTCLOUD_USERNAME
        )
        
        print("Automation completed successfully!")
        
    finally:
        # Clean up temp files
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    run_video_automation()