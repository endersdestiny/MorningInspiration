# Video Morning Automation - Nextcloud Talk Setup Guide

## 🔐 Secure Credential Management

**Important:** Credentials are stored securely using `.env` files and environment variables. Never commit `.env` to version control.

### 1. Set Up Your .env File

The `.env` file is already configured with your credentials. If you need to update it:

1. **Copy the template**: `cp .env.example .env`
2. **Edit .env** with your Nextcloud credentials:
   ```
   NEXTCLOUD_URL=https://drive.mattisoncentral.com
   NEXTCLOUD_USERNAME=ryan_mattisoncentral
   NEXTCLOUD_PASSWORD=
   NEXTCLOUD_TOKEN=
   ```
3. **Leave .env.example** with only the example values - it's for reference only

### 2. Install Dependencies

```bash
pip install python-dotenv
```

### 3. Ensure WatchOften Videos Exist

Place your videos in:
```
D:\AI Automations\WatchOften_Project\watch-often_videos\
```

Each channel should have:
```
channel_name/
  watch-often/
    video1.mp4
    video2.mp4
    ...
```

### 4. Run the Automation

```bash
python video_automation.py
```

### 5. Enable Debug Mode (Optional)

To help troubleshoot issues, set `NEXTCLOUD_DEBUG=1` in `.env` to see API requests/responses.

## 🔒 Security Best Practices

1. **Use `.env` file** - Keep credentials in a `.env` file
2. **Add to `.gitignore`** - Never commit `.env` to version control
3. **Use Personal Access Tokens** - More secure than passwords
4. **Run as non-root user** - Don't run as administrator
5. **Restrict file permissions** - `chmod 600 .env` on Linux/Mac

## How It Works

1. **Scans** videos in `WatchOften_Project/watch-often_videos/`
2. **Picks** a random video
3. **Extracts** audio with FFmpeg
4. **Transcribes** audio using Whisper
5. **Summarizes** the transcript (first 3 sentences)
6. **Saves** transcript and video info to scratchpad
7. **Sends** formatted message to Nextcloud Talk

## Scratchpad Files (after run)

- `video_transcript.txt` - Full transcription
- `video_info.txt` - Video metadata + summary

## Troubleshooting

- **No videos found**: Ensure videos are in the correct structure
- **Whisper model not found**: Install with `pip install openai-whisper`
- **Nextcloud auth failed**: Check your credentials and ensure Talk is enabled
- **FFmpeg not found**: Ensure the path in the script is correct
- **.env file not loading**: Install python-dotenv with `pip install python-dotenv`
- **404 errors**: Run with `NEXTCLOUD_DEBUG=1` to see the actual API response
- **Talk app not enabled**: Ensure Nextcloud Talk app is installed and enabled

## Optional: Schedule with Task Scheduler

To run automatically daily:
1. Open Task Scheduler
2. Create a new task
3. Set trigger (e.g., daily at 8 AM)
4. Action: Start a program
   - Program: `python.exe`
   - Arguments: `D:\AI Automations\video_automation.py`
   - Start in: `D:\AI Automations`

## 📁 File Structure

```
D:\AI Automations/
├── .env                    # Your credentials (gitignored)
├── .env.example            # Template (gitignored)
├── .gitignore              # Excludes sensitive files
├── ffmpeg-9.1/             # FFmpeg installation
├── ffmpeg-9.1.tar.xz       # FFmpeg archive
├── NEXTCLOUD_CONFIG.json   # JSON config template
├── SETUP_INSTRUCTIONS.md   # This file
├── video_automation.py     # Main automation script
└── WatchOften_Project/
    └── watch-often_videos/  # Your video collection
```