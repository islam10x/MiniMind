from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from base64 import b64decode
import httpx
import json
import io
import base64
import os
import time
from dotenv import load_dotenv

load_dotenv()

# --- CONFIGURATION ---
# FIX 1: Add .strip() to remove accidental spaces or newlines from the .env file
API_KEY = os.getenv("GEMINI_API_KEY", "").strip() 

# FIX 2: Check key immediately
if not API_KEY:
    print("WARNING: GEMINI_API_KEY is missing or empty.")

TTS_MODEL = "gemini-2.5-flash-preview-tts"
TEXT_MODEL = "gemini-2.0-flash-exp" 
TTS_VOICE = "Puck" 
TTS_SAMPLE_RATE = 24000 
UPLOADTHING_SECRET = os.getenv("UPLOADTHING_SECRET", "mock_secret")

app = FastAPI(title="NIRD Voice Command API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- UTILITIES ---

def pcm_to_wav(pcm_data, sample_rate=TTS_SAMPLE_RATE):
    wav_file = io.BytesIO()
    wav_file.write(b'RIFF')
    total_size = 36 + len(pcm_data) 
    wav_file.write(total_size.to_bytes(4, byteorder='little'))
    wav_file.write(b'WAVE')
    wav_file.write(b'fmt ')
    wav_file.write((16).to_bytes(4, byteorder='little')) 
    wav_file.write((1).to_bytes(2, byteorder='little')) 
    wav_file.write((1).to_bytes(2, byteorder='little')) 
    wav_file.write(sample_rate.to_bytes(4, byteorder='little'))
    wav_file.write((sample_rate * 2).to_bytes(4, byteorder='little')) 
    wav_file.write((2).to_bytes(2, byteorder='little')) 
    wav_file.write((16).to_bytes(2, byteorder='little')) 
    wav_file.write(b'data')
    wav_file.write(len(pcm_data).to_bytes(4, byteorder='little'))
    wav_file.write(pcm_data)
    return wav_file.getvalue()

async def upload_audio_to_uploadthing(wav_bytes: bytes) -> str:
    timestamp = int(time.time() * 1000)
    filename = f"nird_response_{timestamp}.wav"
    # Mock return
    return f"https://mock-cdn.nird.app/audio/{filename}"

# --- AI LOGIC ---

async def transcribe_audio_with_gemini(audio_bytes: bytes) -> str:
    if not API_KEY: 
        raise HTTPException(500, "GEMINI_API_KEY is not set in environment variables.")
    
    audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
    
    payload = {
        "contents": [{
            "parts": [{
                "inline_data": {
                    "mime_type": "audio/wav", 
                    "data": audio_base64
                }
            }]
        }],
        "generationConfig": {"responseModalities": ["TEXT"]}
    }
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent?key={API_KEY}"
    
    # FIX 3: trust_env=False ignores local proxy settings that might be malformed
    async with httpx.AsyncClient(trust_env=False, timeout=60.0) as client:
        try:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json()
            # Safety check for empty responses
            if 'candidates' in result and result['candidates']:
                return result['candidates'][0]['content']['parts'][0]['text']
            return "" 
        except httpx.HTTPStatusError as e:
            print(f"Gemini API Error: {e.response.text}") # Print exact error from Google
            raise Exception(f"Google API Refused: {e.response.status_code}")

async def analyze_intent_with_gemini(user_text: str) -> dict:
    prompt = f"""
    Role: AI Game Master.
    Analyze this voice command: "{user_text}"
    
    Rules:
    1. Unlocked: Commands about Linux, Open Source, Repairs, Privacy.
    2. Rejected (Big Tech): Commands about Windows, Proprietary Clouds, Buying New.
    3. Rejected (Vague): Nonsense or unrelated text.

    Return JSON:
    {{
        "status": "unlocked" | "rejected_big_tech" | "rejected_vague",
        "response_text": "Short spoken response (max 2 sentences).",
        "card_name": "Name of card unlocked (or null)",
        "language": "en" | "fr"
    }}
    """
    
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"response_mime_type": "application/json"}
    }
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TEXT_MODEL}:generateContent?key={API_KEY}"
    
    async with httpx.AsyncClient(trust_env=False) as client:
        resp = await client.post(url, json=payload)
        return json.loads(resp.json()['candidates'][0]['content']['parts'][0]['text'])

async def generate_tts(text: str):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TTS_MODEL}:generateContent?key={API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE}}}
        }
    }
    async with httpx.AsyncClient(trust_env=False) as client:
        resp = await client.post(url, json=payload)
        return resp.json()['candidates'][0]['content']['parts'][0]['inlineData']['data']

# --- MAIN ENDPOINT ---

@app.post("/process_audio/")
async def process_audio(request: Request):
    try:
        data = await request.json()
        audio_base64 = data.get("audio_file")
        
        if not audio_base64:
            raise HTTPException(400, "Missing audio_file")

        # 1. Transcribe
        try:
            audio_bytes = base64.b64decode(audio_base64)
            print(f"Transcribing {len(audio_bytes)} bytes of audio...") # Debug log
            user_text = await transcribe_audio_with_gemini(audio_bytes)
            print(f"Transcribed: '{user_text}'") # Debug log
        except Exception as e:
            # Print the actual error to the console so we can see it
            print(f"STT CRASH: {e}")
            raise HTTPException(400, detail=f"STT Error: {str(e)}")
        
        # 2. Analyze Intent
        analysis = await analyze_intent_with_gemini(user_text)
        
        # 3. Generate TTS
        tts_base64 = await generate_tts(analysis['response_text'])
        wav_bytes = pcm_to_wav(b64decode(tts_base64))
        
        # 4. Upload
        audio_url = await upload_audio_to_uploadthing(wav_bytes)

        return {
            "success": True,
            "input_text": user_text,
            "response_text": analysis['response_text'],
            "audio_url": audio_url,
            "status": analysis['status'],
            "card_unlocked": analysis['card_name']
        }

    except Exception as e:
        print(f"Server Error: {e}")
        # Return the error as a 500 so the client sees the message
        raise HTTPException(500, detail=str(e))