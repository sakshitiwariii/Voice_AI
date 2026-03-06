from dotenv import load_dotenv
import os
load_dotenv()
from google import genai
client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
print('API KEY USED', os.getenv('GEMINI_API_KEY'))
print('Listing models:')
models = client.models.list()
for m in models:
    # print full repr for debugging
    print(m)
    # also show name explicitly if available
    try:
        print('name', m.name)
    except Exception:
        pass
