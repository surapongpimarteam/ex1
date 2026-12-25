import asyncio
import json
from pyscript import document, window
from pyodide.ffi import create_proxy
from js import Object

count = 0
running = False
loop_task = None
client = None
mqtt_ready = False

def set_status(msg: str):
    document.getElementById("status").innerText = f"สถานะ: {msg}"

def render_count():
    document.getElementById("count-display").innerText = str(count)

def get_cfg():
    return {
        "host": document.getElementById("mqtt-host").value.strip(),
        "port": int(document.getElementById("mqtt-port").value.strip() or "443"),
        "user": document.getElementById("mqtt-user").value.strip(),
        "password": document.getElementById("mqtt-pass").value,
        "topic": document.getElementById("mqtt-topic").value.strip(),
        "interval_ms": max(200, int(document.getElementById("interval-ms").value or "1000")),
    }

def publish_count(val: int):
    cfg = get_cfg()
    if client is None or not mqtt_ready:
        return
    payload = json.dumps({"count": val})
    # แก้เป็น window.Paho.MQTT.Message สำหรับ paho-mqtt 1.0.1
##    msg = window.Paho.MQTT.Message.new(payload)
    msg = window.Paho.MQTT.Message.new(payload)
    msg.destinationName = cfg["topic"]
    msg.qos = 0
    client.send(msg)

def connect_mqtt(event=None):
    global client, mqtt_ready
    cfg = get_cfg()
    if not cfg["host"] or not cfg["topic"]:
        set_status("กรุณากรอก Host และ Topic")
        return

    client_id = f"py-counter-{window.crypto.randomUUID()[:8]}"
    # แก้เป็น window.Paho.MQTT.Client สำหรับ paho-mqtt 1.0.1
##    client = window.Paho.MQTT.Client.new(cfg["host"], cfg["port"], "/mqtt", client_id)
##    client = window.Paho.MQTT.Client(cfg["host"], cfg["port"], "/mqtt", client_id)
    client = window.Paho.MQTT.Client.new(cfg["host"], cfg["port"], "/mqtt", client_id)

    def on_connect(response_object=None):
        global mqtt_ready
        mqtt_ready = True
        set_status(f"เชื่อมต่อ MQTT สำเร็จ -> {cfg['topic']}")
        publish_count(count)

    def on_connection_lost(response_object):
        global mqtt_ready
        mqtt_ready = False
        set_status(f"หลุดการเชื่อมต่อ MQTT: {response_object.errorMessage}")

    def on_failure(err):
        global mqtt_ready
        mqtt_ready = False
        set_status(f"เชื่อมต่อล้มเหลว: {err.errorMessage}")

    client.onConnectionLost = create_proxy(on_connection_lost)

    opts = Object.new()
    opts.useSSL = True
    opts.onSuccess = create_proxy(on_connect)
    opts.onFailure = create_proxy(on_failure)
    if cfg["user"]:
        opts.userName = cfg["user"]
        opts.password = cfg["password"]

    set_status("กำลังเชื่อมต่อ WSS...")
    client.connect(opts)

async def auto_loop():
    global count, running
    while running:
        cfg = get_cfg()
        await asyncio.sleep(cfg["interval_ms"] / 1000.0)
        if not running:
            break
        count += 1
        render_count()
        try:
            publish_count(count)
        except Exception as exc:
            running = False
            set_status(f"ส่งค่าไม่สำเร็จ: {exc}")
            break

def start_loop(event=None):
    global running, loop_task
    if not mqtt_ready:
        set_status("กรุณาเชื่อมต่อ MQTT ก่อน")
        return
    if running:
        return
    running = True
    set_status("กำลังนับวนซ้ำผ่าน Wi-Fi")
    loop_task = asyncio.create_task(auto_loop())

def stop_loop(event=None):
    global running, loop_task
    running = False
    if loop_task is not None:
        loop_task.cancel()
        loop_task = None
    set_status("หยุดการนับชั่วคราว")

def reset_count(event=None):
    global count
    count = 0
    render_count()
    if mqtt_ready:
        publish_count(count)
