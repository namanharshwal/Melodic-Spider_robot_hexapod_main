import sys
import json
import requests
import re

def main():
    try:
        data = sys.stdin.read()
        # Remove ALL literal JSON surrogate escapes to prevent NVIDIA JSON parser crash
        data = re.sub(r'\\u[dD][0-9a-fA-F]{3}', '', data)
        req_data = json.loads(data)
        
        api_key = req_data.get('apiKey')
        model = req_data.get('model', 'meta/llama-3.2-11b-vision-instruct')
        messages = req_data.get('messages', [])
        
        url = "https://integrate.api.nvidia.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "python-requests/2.18.4"
        }
        
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": 1024,
            "temperature": 1,
            "stream": False
        }
        
        r = requests.post(url, headers=headers, json=payload, timeout=20)
        
        if r.status_code == 200:
            print(json.dumps({"success": True, "data": r.json()}))
        else:
            print(json.dumps({"success": False, "error": f"HTTP {r.status_code}: {r.text}"}))
            
    except Exception as e:
        print(json.dumps({"success": False, "error": str(e)}))

if __name__ == '__main__':
    main()
