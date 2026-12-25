import asyncio
from pyscript import document, window

count = 0
running = False
task = None
client = None

def set_status(msg):
    document.getElementById("status").innerText = f"สถานะ: {msg}"

def ensure_mqtt():
    global client
    if client is not None:
        return client
    # ใช้ Public Broker แบบ WSS (เปลี่ยน topic ให้ไม่ซ้ำกับคนอื่น)
    client = window.mqtt.connect("wss://broker.emqx.io:8084/mqtt")
    return client

def publish_count(val):
    topic = document.getElementById("topic").value.strip()
    c = ensure_mqtt()
    c.publish(topic, str(val))

async def loop_worker():
    global count, running
    while running:
        try:
            ms = float(document.getElementById("interval-ms").value)
            delay = max(0.2, ms / 1000.0)
        except Exception:
            delay = 1.0
        await asyncio.sleep(delay)
        if not running:
            break
        count += 1
        document.getElementById("count-display").innerText = str(count)
        publish_count(count)

async def start_loop(event):
    global running, task
    if running:
        return
    running = True
    ensure_mqtt()
    publish_count(count)
    set_status("กำลังนับวนซ้ำและส่งผ่าน Wi-Fi")
    task = asyncio.create_task(loop_worker())

async def stop_loop(event):
    global running, task
    running = False
    if task is not None:
        task.cancel()
        task = None
    set_status("หยุดนับแล้ว")

async def reset_count(event):
    global count
    count = 0
    document.getElementById("count-display").innerText = "0"
    publish_count(count)
    set_status("รีเซ็ตเป็น 0 แล้ว")
