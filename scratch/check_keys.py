from groq import Groq
import os, json
from dotenv import load_dotenv

load_dotenv('.env')
c = Groq(api_key=os.getenv('GROQ_API_KEY'))
model = 'openai/gpt-oss-120b'
prompt = '''Return a JSON object containing key "recommendations" which is a list of objects with keys: id, finding, evidence, business_impact, recommended_action, priority, expected_outcome, risk_tradeoff, time_horizon, confidence, supporting_metrics, confidence_rationale.'''
res = c.chat.completions.create(
    model=model,
    messages=[{'role': 'user', 'content': prompt}],
    response_format={'type': 'json_object'}
)
print("PARSED KEYS:", json.loads(res.choices[0].message.content).keys())
print("SAMPLE:", res.choices[0].message.content[:300])
