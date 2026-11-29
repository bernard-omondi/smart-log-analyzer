import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv('.env.local')

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("⚠️ Error: GEMINI_API_KEY not found in environment variables.")
    exit(1)

# Initialize client with a 60-second timeout
client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=60000)
)

def generate_log_insights(top_ips: list, error_rates: list) -> str:
    prompt = f"""
    You are a Senior Site Reliability Engineer (SRE) and Cybersecurity Expert.
    Analyze the following Apache log metrics from our production server:

    Top IPs by Request Count:
    {top_ips}

    Error Rates per Endpoint:
    {error_rates}

    Please provide a concise, 2-paragraph executive summary:
    1. Identify any potential security threats (e.g., DDoS attempts, scraping, brute force).
    2. Suggest actionable performance optimizations based on the error rates.
    
    Keep the tone professional, technical, and direct.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",  # <--- MUST use 3.8 as requested by Google
            contents=prompt
        )
        return response.text
    except Exception as e:
        return f"❌ AI Analysis failed: {str(e)}"

if __name__ == "__main__":
    print("Testing Gemini API connection...\n")
    mock_ips = [
        {"ip": "198.51.100.7", "request_count": 1500},
        {"ip": "203.0.113.5", "request_count": 800},
        {"ip": "192.168.1.1", "request_count": 5}
    ]
    mock_errors = [
        {"endpoint": "/api/login", "error_rate": "45%"},
        {"endpoint": "/index.html", "error_rate": "0%"}
    ]
    
    print("Sending request to Gemini (this may take up to 60 seconds)...")
    result = generate_log_insights(mock_ips, mock_errors)
    print("\n--- AI RESPONSE ---")
    print(result)
    print("-------------------")
