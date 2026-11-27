import sys
sys.path.insert(0, ".")
from backend.utils.config import settings
from backend.ai.groq_service import GroqReasoningService
from groq import Groq
import json

client = Groq(api_key=settings.GROQ_API_KEY)
model = GroqReasoningService.get_model()

# Run the exact prompt builder
res = client.chat.completions.create(
    model=model,
    messages=[{"role": "user", "content": "Return a JSON object with key 'recommendations' containing a list of actions with id, finding, evidence."}],
    temperature=0.1,
    response_format={"type": "json_object"}
)
print("RAW RESULT:", res.choices[0].message.content)
