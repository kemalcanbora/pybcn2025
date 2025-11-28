import asyncio
from bleak import BleakClient
from dataclasses import dataclass, field
from typing import Optional, List
from qwen_agent.tools.base import BaseTool, register_tool
from qwen_agent.agents import Assistant
from qwen_agent.utils.output_beautify import typewriter_print
import torch
import time
from datetime import datetime

# ============== BLE Configuration ==============
ESP32_DEVICES = {
    "ESP32-DUAL": "7CDFDB1A-9DBE-32EC-5DBE-BE655C33A080",  # MPU6050
    "ESP32-DUAL-1": "E1DAD807-15B1-4DEB-6E62-CB6CF26C6278",  # DHT22
    "ESP32-DUAL-2": "E13D5CD7-2CD3-DB36-A4DD-6B84F186665C",  # LDR
}

SERVICE_UUID = "11111111-1111-1111-1111-111111111111"
TX_UUID = "22222222-2222-2222-2222-222222222222"

COLLECTION_PERIOD = 30  # seconds


@dataclass
class SensorReading:
    timestamp: float
    sensor_type: str  # "MPU", "DHT", "LDR"
    raw_data: str
    # Parsed values
    accel_x: Optional[float] = None
    accel_y: Optional[float] = None
    accel_z: Optional[float] = None
    gyro_x: Optional[float] = None
    gyro_y: Optional[float] = None
    gyro_z: Optional[float] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    light: Optional[int] = None


@dataclass
class DataCollector:
    readings: List[SensorReading] = field(default_factory=list)
    is_collecting: bool = True

    def add_reading(self, reading: SensorReading):
        if self.is_collecting:
            self.readings.append(reading)

    def clear(self):
        self.readings = []

    def get_summary(self):
        if not self.readings:
            return None

        # Separate by sensor type
        mpu_readings = [r for r in self.readings if r.sensor_type == "MPU"]
        dht_readings = [r for r in self.readings if r.sensor_type == "DHT"]
        ldr_readings = [r for r in self.readings if r.sensor_type == "LDR"]

        summary = {
            "period_seconds": COLLECTION_PERIOD,
            "total_readings": len(self.readings),
        }

        # MPU6050 stats
        if mpu_readings:
            vibrations = []
            for r in mpu_readings:
                if None not in (r.accel_x, r.accel_y, r.accel_z):
                    vib = ((r.accel_x ** 2 + r.accel_y ** 2 + (r.accel_z - 1) ** 2) ** 0.5)
                    vibrations.append(vib)

            if vibrations:
                summary["vibration"] = {
                    "readings": len(vibrations),
                    "avg": sum(vibrations) / len(vibrations),
                    "max": max(vibrations),
                    "min": min(vibrations),
                }

        # DHT22 stats
        if dht_readings:
            temps = [r.temperature for r in dht_readings if r.temperature is not None]
            humids = [r.humidity for r in dht_readings if r.humidity is not None]

            if temps:
                summary["temperature"] = {
                    "readings": len(temps),
                    "avg": sum(temps) / len(temps),
                    "max": max(temps),
                    "min": min(temps),
                }
            if humids:
                summary["humidity"] = {
                    "readings": len(humids),
                    "avg": sum(humids) / len(humids),
                    "max": max(humids),
                    "min": min(humids),
                }

        # LDR stats
        if ldr_readings:
            lights = [r.light for r in ldr_readings if r.light is not None]
            if lights:
                summary["light"] = {
                    "readings": len(lights),
                    "avg": sum(lights) / len(lights),
                    "max": max(lights),
                    "min": min(lights),
                }

        return summary

    def to_prompt(self):
        """Format collected data for LLM analysis"""
        summary = self.get_summary()
        if not summary:
            return "No sensor data collected."

        prompt = f"""
Factory Sensor Report (Last {summary['period_seconds']} seconds):
Total readings collected: {summary['total_readings']}

"""
        if "temperature" in summary:
            t = summary["temperature"]
            prompt += f"""TEMPERATURE (DHT22):
  - Readings: {t['readings']}
  - Average: {t['avg']:.1f}°C
  - Range: {t['min']:.1f}°C to {t['max']:.1f}°C

"""

        if "humidity" in summary:
            h = summary["humidity"]
            prompt += f"""HUMIDITY (DHT22):
  - Readings: {h['readings']}
  - Average: {h['avg']:.1f}%
  - Range: {h['min']:.1f}% to {h['max']:.1f}%

"""

        if "light" in summary:
            l = summary["light"]
            prompt += f"""LIGHT LEVEL (G5516 LDR, scale 0-4095):
  - Readings: {l['readings']}
  - Average: {l['avg']:.0f}
  - Range: {l['min']} to {l['max']}

"""

        if "vibration" in summary:
            v = summary["vibration"]
            prompt += f"""VIBRATION (MPU-6050, magnitude in g):
  - Readings: {v['readings']}
  - Average: {v['avg']:.3f}g
  - Max: {v['max']:.3f}g
  - Min: {v['min']:.3f}g

"""

        prompt += "Analyze these readings and take appropriate actions if any thresholds are exceeded."
        return prompt


collector = DataCollector()


# ============== Agent Tools ==============
@register_tool("call_emergency")
class CallEmergency(BaseTool):
    description = "Alerts emergency services for critical safety issues"

    def call(self, params=None, **kwargs):
        print(f"\n🚨 EMERGENCY ALERT!")
        return "Emergency services notified!"


@register_tool("activate_ventilation")
class ActivateVentilation(BaseTool):
    description = "Turns on extra ventilation for humidity/temperature issues"

    def call(self, params=None, **kwargs):
        print(f"\n💨 VENTILATION ACTIVATED")
        return "Extra ventilation system has been turned ON."


@register_tool("increase_lighting")
class IncreaseLighting(BaseTool):
    description = "Increases lighting when light levels are too dim"

    def call(self, params=None, **kwargs):
        print(f"\n💡 LIGHTING INCREASED")
        return "Additional lighting has been turned ON."


@register_tool("request_maintenance")
class RequestMaintenance(BaseTool):
    description = "Sends maintenance request for equipment vibration issues"

    def call(self, params=None, **kwargs):
        print(f"\n🔧 MAINTENANCE REQUESTED")
        return "Maintenance team has been notified."


@register_tool("send_alert")
class SendAlert(BaseTool):
    description = "Sends warning alert to supervisors"

    def call(self, params=None, **kwargs):
        print(f"\n⚠️ ALERT SENT TO SUPERVISORS")
        return "Alert sent to supervisors."


# ============== Agent Configuration ==============
system_content = '''
You are a factory safety monitoring agent analyzing batch sensor data collected over 30 seconds.

SENSOR THRESHOLDS:

1. LIGHT (G5516 LDR, scale 0-4095):
   - Good: > 800 — adequate lighting
   - Dim: 300-800 — monitor
   - Too Dark: < 300 — INCREASE LIGHTING

2. HUMIDITY (DHT22):
   - Normal: 30-60%
   - High: 60-70% — activate ventilation
   - Critical: > 70% — activate ventilation + alert

3. TEMPERATURE (DHT22):
   - Normal: 18-26°C
   - Warm: 26-32°C — monitor
   - Hot: > 32°C — activate ventilation + alert

4. VIBRATION (MPU-6050, magnitude in g):
   - Normal: < 0.1g
   - Elevated: 0.1-0.3g — monitor
   - High: > 0.3g — REQUEST MAINTENANCE

DECISION RULES:
- Analyze AVERAGE values for general trends
- Check MAX values for spikes/anomalies
- Take action when thresholds exceeded
- Briefly explain your reasoning

AVAILABLE TOOLS:
- call_emergency: Life-threatening situations
- activate_ventilation: Humidity/temperature issues
- increase_lighting: Dim lighting
- request_maintenance: Equipment vibration
- send_alert: Warning supervisors
'''

llm_cfg = {
    'model': "Qwen/Qwen3-0.6B",
    'model_type': 'transformers',
    'device': 'cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu',
    'generate_cfg': {
        'max_input_tokens': 2048,
        'temperature': 0.7,
        'top_p': 0.9,
    },
}

bot = Assistant(
    llm=llm_cfg,
    name='Factory Safety Agent',
    description='Monitors factory sensors and takes safety actions.',
    function_list=[
        "call_emergency",
        "activate_ventilation",
        "increase_lighting",
        "request_maintenance",
        "send_alert"
    ],
    system_message=system_content,
)


# ============== BLE Functions ==============
def parse_and_store(device_name: str, raw: str):
    global collector

    reading = SensorReading(
        timestamp=time.time(),
        sensor_type="",
        raw_data=raw
    )

    try:
        # MPU6050: A:0.21,-0.91,-0.41;G:-0.7,-0.6,0.3
        if raw.startswith("A:"):
            reading.sensor_type = "MPU"
            parts = raw.split(";")
            accel = parts[0][2:].split(",")
            gyro = parts[1][2:].split(",")
            reading.accel_x = float(accel[0])
            reading.accel_y = float(accel[1])
            reading.accel_z = float(accel[2])
            reading.gyro_x = float(gyro[0])
            reading.gyro_y = float(gyro[1])
            reading.gyro_z = float(gyro[2])

        # DHT22: T:17.9;H:48.5
        elif raw.startswith("T:"):
            reading.sensor_type = "DHT"
            parts = raw.split(";")
            reading.temperature = float(parts[0][2:])
            reading.humidity = float(parts[1][2:])

        # LDR: L:2017
        elif raw.startswith("L:"):
            reading.sensor_type = "LDR"
            reading.light = int(raw[2:])

        collector.add_reading(reading)

        # Print to terminal
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [{device_name}] {raw}")

    except Exception as e:
        print(f"Parse error: {e}")


def create_notification_handler(device_name):
    def notification_handler(sender, data):
        raw = data.decode('utf-8', errors='ignore')
        parse_and_store(device_name, raw)

    return notification_handler


async def connect_to_device(device_address, device_name):
    while True:
        try:
            async with BleakClient(device_address, timeout=20.0) as client:
                if not client.is_connected:
                    await asyncio.sleep(5)
                    continue
                print(f"✅ [{device_name}] Connected!")
                await client.start_notify(TX_UUID, create_notification_handler(device_name))
                while client.is_connected:
                    await asyncio.sleep(1)
        except Exception as e:
            print(f"❌ [{device_name}] Error: {e}")
            await asyncio.sleep(5)


# ============== Main Loop ==============
async def collection_cycle():
    """Collect data for 30 seconds, then analyze with LLM"""
    global collector

    cycle = 1
    while True:
        # === COLLECTION PHASE ===
        print("\n" + "=" * 60)
        print(f"📡 CYCLE {cycle}: COLLECTING DATA ({COLLECTION_PERIOD} seconds)...")
        print("=" * 60)

        collector.clear()
        collector.is_collecting = True

        # Wait and show countdown
        for remaining in range(COLLECTION_PERIOD, 0, -5):
            await asyncio.sleep(5)
            print(f"    ⏱️  {remaining - 5} seconds remaining...")

        collector.is_collecting = False

        # === ANALYSIS PHASE ===
        print("\n" + "=" * 60)
        print(f"🤖 CYCLE {cycle}: ANALYZING WITH LLM AGENT...")
        print("=" * 60)

        summary = collector.get_summary()
        if summary:
            print(f"\n📊 Summary: {summary['total_readings']} readings collected")
            if "temperature" in summary:
                print(
                    f"   🌡️  Temp: {summary['temperature']['avg']:.1f}°C (range: {summary['temperature']['min']:.1f}-{summary['temperature']['max']:.1f})")
            if "humidity" in summary:
                print(
                    f"   💧 Humidity: {summary['humidity']['avg']:.1f}% (range: {summary['humidity']['min']:.1f}-{summary['humidity']['max']:.1f})")
            if "light" in summary:
                print(
                    f"   💡 Light: {summary['light']['avg']:.0f} (range: {summary['light']['min']}-{summary['light']['max']})")
            if "vibration" in summary:
                print(f"   📳 Vibration: avg={summary['vibration']['avg']:.3f}g, max={summary['vibration']['max']:.3f}g")

        print("\n" + "-" * 60)
        print("🧠 Agent Response:")
        print("-" * 60)

        prompt = collector.to_prompt()
        messages = [
            {'role': 'system', 'content': system_content},
            {'role': 'user', 'content': prompt}
        ]

        response_plain_text = ''
        for response in bot.run(messages):
            response_plain_text = typewriter_print(response, response_plain_text)

        print("\n" + "=" * 60)
        cycle += 1


async def main():
    print("🏭 Factory Safety Monitoring System")
    print("=" * 60)
    print(f"Mode: Batch collection ({COLLECTION_PERIOD}s) + LLM analysis")
    print("=" * 60 + "\n")

    tasks = [
        asyncio.create_task(connect_to_device(addr, name))
        for name, addr in ESP32_DEVICES.items()
    ]

    # Add collection cycle task
    tasks.append(asyncio.create_task(collection_cycle()))

    try:
        await asyncio.gather(*tasks)
    except KeyboardInterrupt:
        print("\n\nShutting down...")


if __name__ == "__main__":
    asyncio.run(main())