import requests
import base64
import os
import sys
import time

# --- CONFIGURATION ---
API_URL = "http://localhost:8000"
AUDIO_FILENAME = "test_audio.wav"

def test_real_audio():
    print("\n" + "="*60)
    print(f"TESTING WITH REAL AUDIO FILE: {AUDIO_FILENAME}")
    print("="*60)

    # 1. Validation
    if not os.path.exists(AUDIO_FILENAME):
        print(f"❌ ERROR: File '{AUDIO_FILENAME}' not found.")
        print("   Please place your real .wav recording in this directory.")
        sys.exit(1)

    # 2. Prepare the Audio
    print(f"➤ Reading {AUDIO_FILENAME}...")
    with open(AUDIO_FILENAME, "rb") as f:
        file_bytes = f.read()
        audio_b64 = base64.b64encode(file_bytes).decode("utf-8")
        
    print(f"➤ File size: {len(file_bytes)} bytes")

    # 3. Send to Server (No user_id required)
    payload = {
        "audio_file": audio_b64
    }

    print("➤ Sending to AI Backend (Transcribe -> Analyze -> TTS)...")
    start_time = time.time()
    
    try:
        response = requests.post(f"{API_URL}/process_audio/", json=payload, timeout=60)
        duration = time.time() - start_time
        
        print(f"\n✔ Request finished in {duration:.2f}s")
        print(f"➤ Status Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            
            print("\n" + "-"*30)
            print("🧠 AI ANALYSIS RESULT")
            print("-"*30)
            print(f"1. HEARD (STT):    \"{data.get('input_text')}\"")
            print(f"2. INTENT:         {data.get('status')}")
            print(f"3. CARD UNLOCKED:  {data.get('card_unlocked')}")
            print(f"4. REPLY (Text):   \"{data.get('response_text')}\"")
            print(f"5. REPLY (Audio):  {data.get('audio_url')}")
            print("-"*30)
            
        else:
            print(f"\n❌ SERVER ERROR: {response.text}")

    except requests.exceptions.ConnectionError:
        print("\n❌ CONNECTION FAILED")
        print("   Is the server running? (Run: 'uvicorn main:app --reload')")
    except Exception as e:
        print(f"\n❌ UNEXPECTED ERROR: {e}")

if __name__ == "__main__":
    test_real_audio()