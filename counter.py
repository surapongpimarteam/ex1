import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(SCRIPT_DIR, "c.json")

def run_counter():
    with open(JSON_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    new_count = 1
    for item in data.get("setup", []):
        if item.get("id") == "cnt_value":
            try:
                current = int(item.get("content", "0"))
            except ValueError:
                current = 0
            new_count = current + 1
            item["content"] = str(new_count)

    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"อัปเดตสำเร็จ! ค่า CNT ใหม่คือ: {new_count}")

if __name__ == "__main__":
    run_counter()
