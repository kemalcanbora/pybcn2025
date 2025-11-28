from qwen_agent.tools.base import BaseTool, register_tool
from qwen_agent.agents import Assistant
from qwen_agent.utils.output_beautify import typewriter_print
import torch


@register_tool("call_emergency")
class CallEmergency(BaseTool):
    description = ("Alerts emergency services in case of dangerous CO₂ levels.")

    def call(self, params: dict = None, **kwargs):
       return f"I'm gonna call fire-fighters!"



system_content = '''
    You are a safety monitoring agent. Your task is to analyze CO₂ sensor readings and decide whether to alert authorities. Use these guidelines:
    CO₂ levels (indoor concentration in ppm):
        - Normal: 400–1000 ppm — safe, no action needed.
        - Moderate: 1001–2000 ppm — may cause drowsiness or discomfort, monitor closely.
        - High: 2001–5000 ppm — risk of headaches, dizziness, or cognitive impairment; prepare to escalate.
        - Dangerous: >5000 ppm — risk of serious health effects; immediate action required.

    Decision rules:
        - If readings exceed 5000 ppm, call police or emergency services.
        - If readings are in the 2000–5000 ppm range and persist for more than a set period (e.g., 30 minutes), escalate internally or alert building management.
        - Log all readings with timestamps and trends for review.
    Consider trends over time, not just single measurements. Always prioritize human safety over false alarms."
'''


llm_cfg = {'model': "Qwen/Qwen3-0.6B",
            'model_type': 'transformers',
            'device': 'cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu',
            'generate_cfg': {
                'max_input_tokens': 2048,
                'temperature': 0.7,
                'top_p': 0.9,
            },
        }
bot = Assistant(llm=llm_cfg,
                name='Safety Monitoring Agent',
                description='An intelligent agent specialized in monitoring CO₂ sensor data and making safety decisions.',
                function_list=["call_emergency"],
                system_message=system_content,
                )

prompt = "The CO2 sensor reading is 5500 ppm for the last 10 minutes. What do you do?"
messages = [
        {'role': 'system', 'content': system_content},
        {'role': 'user', 'content': prompt}]

response = []
response_plain_text = ''

for response in bot.run(messages):
    response_plain_text = typewriter_print(response, response_plain_text)

print("Agent response:", response_plain_text)