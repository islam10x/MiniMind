# Testing Guide: Speech-to-Text and Text-to-Speech AI Model

This guide provides step-by-step instructions to test the complete STT → TTS pipeline.

## Prerequisites

1. **Python 3.8+** installed
2. **Google Gemini API Key** - Get one from [Google AI Studio](https://makersuite.google.com/app/apikey)
3. **Virtual environment** (recommended)

## Step 1: Setup Environment

### 1.1 Activate Virtual Environment
```bash
# Windows
.\venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 1.2 Install Dependencies
```bash
pip install -r requirements.txt
```

### 1.3 Set API Key
Set your Gemini API key as an environment variable:

**Windows (PowerShell):**
```powershell
$env:GEMINI_API_KEY="your-api-key-here"
```

**Windows (Command Prompt):**
```cmd
set GEMINI_API_KEY=your-api-key-here
```

**Linux/Mac:**
```bash
export GEMINI_API_KEY="your-api-key-here"
```

**Or create a `.env` file** (recommended for development):
```
GEMINI_API_KEY=your-api-key-here
```

Then install `python-dotenv` and load it in your code (already in requirements).

## Step 2: Start the Server

```bash
uvicorn main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

## Step 3: Test the API Endpoints

### Option A: Test STT Endpoint (Speech-to-Text)

#### 3.1 Prepare an Audio File
- Record a short audio file (WAV, MP3, or other supported format)
- Or use a sample audio file
- Example phrases to test:
  - "Start the frugal migration to Linux"
  - "I want to use LibreOffice"
  - "What about the weather?" (should be rejected as vague)

#### 3.2 Test STT Endpoint

**Using curl (PowerShell):**
```powershell
$audioBytes = [System.IO.File]::ReadAllBytes("path\to\your\audio.wav")
$base64Audio = [Convert]::ToBase64String($audioBytes)
$body = @{
    audio_file = $base64Audio
    user_id = "test_user_123"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/transcribe/" -Method Post -Body $body -ContentType "application/json"
```

**Using Python:**
```python
import requests
import base64

# Read audio file
with open("your_audio.wav", "rb") as f:
    audio_bytes = f.read()
    audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')

# Send request
response = requests.post(
    "http://localhost:8000/transcribe/",
    json={
        "audio_file": audio_base64,
        "user_id": "test_user_123"
    }
)

print(response.json())
```

**Using curl (Linux/Mac):**
```bash
curl -X POST "http://localhost:8000/transcribe/" \
  -H "Content-Type: application/json" \
  -d '{
    "audio_file": "'$(base64 -i your_audio.wav)'",
    "user_id": "test_user_123"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "transcribed_text": "Start the frugal migration to Linux",
  "user_id": "test_user_123",
  "audio_format": "unknown"
}
```

### Option B: Test Full Pipeline (STT → TTS)

#### 3.3 Test Complete Pipeline

**Using Python:**
```python
import requests
import base64

# Read audio file
with open("your_audio.wav", "rb") as f:
    audio_bytes = f.read()
    audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')

# Send request to process_audio with audio
response = requests.post(
    "http://localhost:8000/process_audio/",
    json={
        "audio_file": audio_base64,
        "user_id": "test_user_123"
    }
)

result = response.json()
print("Response Text:", result["response_text"])
print("Audio URL:", result["audio_url"])
print("Status:", result["status"])
```

**Using curl (PowerShell):**
```powershell
$audioBytes = [System.IO.File]::ReadAllBytes("path\to\your\audio.wav")
$base64Audio = [Convert]::ToBase64String($audioBytes)
$body = @{
    audio_file = $base64Audio
    user_id = "test_user_123"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/process_audio/" -Method Post -Body $body -ContentType "application/json"
```

**Expected Response:**
```json
{
  "success": true,
  "response_text": "NIRD Validation! Your command is perfectly aligned. The 'Frugal Migration Card' is added to your Deck of Freedom.",
  "audio_url": "https://mock-cdn.nird.app/audio/test_user_123_1234567890.wav",
  "educational_note": "STT Language: EN -> Analyse T2T: unlocked. Audio uploaded to: https://mock-cdn.nird.app/audio/test_user_123_1234567890.wav.",
  "voice_used": "Puck",
  "status": "unlocked"
}
```

### Option C: Test TTS Only (Text-to-Speech)

#### 3.4 Test TTS with Pre-transcribed Text

**Using Python:**
```python
import requests

response = requests.post(
    "http://localhost:8000/process_audio/",
    json={
        "stt_text": "Start the frugal migration to Linux",
        "user_id": "test_user_123"
    }
)

result = response.json()
print("Response Text:", result["response_text"])
print("Audio URL:", result["audio_url"])
```

**Using curl:**
```bash
curl -X POST "http://localhost:8000/process_audio/" \
  -H "Content-Type: application/json" \
  -d '{
    "stt_text": "Start the frugal migration to Linux",
    "user_id": "test_user_123"
  }'
```

## Step 4: Test Different Scenarios

### 4.1 Test NIRD Commands (Should Succeed)
- "I want to migrate to Linux"
- "Let's use LibreOffice"
- "Start reconditioning old computers"
- "We need data sovereignty"

### 4.2 Test Big Tech Commands (Should Be Rejected)
- "Install Windows"
- "Buy a new Microsoft license"
- "Use Google Drive"
- "Get Adobe software"

### 4.3 Test Vague Commands (Should Be Rejected)
- "What about the weather?"
- "Hello"
- "How are you?"

## Step 5: Verify Audio Output

The TTS endpoint returns an `audio_url`. To actually play the audio:

1. **If using mock UploadThing**: The URL is a mock URL, so you won't be able to download it. For testing, you can modify the code to return base64 audio directly.

2. **Alternative**: Modify the code temporarily to return base64 audio:
   ```python
   # In process_audio endpoint, replace audio_url with:
   "audio_base64": base64.b64encode(wav_bytes).decode('utf-8')
   ```

3. **Decode and save audio**:
   ```python
   import base64
   
   audio_base64 = result["audio_base64"]
   audio_bytes = base64.b64decode(audio_base64)
   
   with open("output.wav", "wb") as f:
       f.write(audio_bytes)
   ```

## Step 6: Check API Documentation

Visit the interactive API documentation:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

Here you can:
- See all available endpoints
- Test endpoints directly from the browser
- View request/response schemas

## Troubleshooting

### Error: "GEMINI_API_KEY not configured"
- Make sure you set the environment variable correctly
- Restart the server after setting the variable
- Check that the variable is set in the same terminal session

### Error: "Failed to transcribe audio"
- Check that your audio file is in a supported format (WAV, MP3, etc.)
- Ensure the audio file is not corrupted
- Verify your API key has access to Gemini API

### Error: "API Error: 401"
- Your API key is invalid or expired
- Get a new key from Google AI Studio

### Error: "API Error: 429"
- You've exceeded the rate limit
- Wait a few minutes and try again
- Consider upgrading your API plan

### Audio URL is Mock
- This is expected if UploadThing is not configured
- For testing, modify the code to return base64 audio directly

## Quick Test Script

Save this as `test_api.py`:

```python
import requests
import base64
import os

API_URL = "http://localhost:8000"
USER_ID = "test_user_123"

def test_tts_only():
    """Test TTS with text input"""
    print("\n=== Testing TTS Only ===")
    response = requests.post(
        f"{API_URL}/process_audio/",
        json={
            "stt_text": "Start the frugal migration to Linux",
            "user_id": USER_ID
        }
    )
    print("Status Code:", response.status_code)
    print("Response:", response.json())

def test_stt_only(audio_file_path):
    """Test STT with audio file"""
    print("\n=== Testing STT Only ===")
    with open(audio_file_path, "rb") as f:
        audio_bytes = f.read()
        audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
    
    response = requests.post(
        f"{API_URL}/transcribe/",
        json={
            "audio_file": audio_base64,
            "user_id": USER_ID
        }
    )
    print("Status Code:", response.status_code)
    print("Response:", response.json())

def test_full_pipeline(audio_file_path):
    """Test complete STT → TTS pipeline"""
    print("\n=== Testing Full Pipeline ===")
    with open(audio_file_path, "rb") as f:
        audio_bytes = f.read()
        audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
    
    response = requests.post(
        f"{API_URL}/process_audio/",
        json={
            "audio_file": audio_base64,
            "user_id": USER_ID
        }
    )
    print("Status Code:", response.status_code)
    result = response.json()
    print("Transcribed Text:", result.get("response_text", "N/A"))
    print("Status:", result.get("status", "N/A"))
    print("Audio URL:", result.get("audio_url", "N/A"))

if __name__ == "__main__":
    # Test 1: TTS only
    test_tts_only()
    
    # Test 2: STT only (if you have an audio file)
    # audio_path = "test_audio.wav"
    # if os.path.exists(audio_path):
    #     test_stt_only(audio_path)
    #     test_full_pipeline(audio_path)
    # else:
    #     print(f"\nSkipping STT tests - {audio_path} not found")
```

Run it:
```bash
python test_api.py
```

## Next Steps

1. **Configure UploadThing** (if you want real audio hosting):
   - Get UploadThing credentials
   - Set `UPLOADTHING_SECRET` and `UPLOADTHING_APP_ID` environment variables

2. **Configure Firebase** (if you want real history tracking):
   - Set up Firebase project
   - Add Firebase credentials

3. **Deploy** to production:
   - Use a proper ASGI server (Gunicorn + Uvicorn)
   - Set up proper environment variable management
   - Configure CORS for your frontend domain

