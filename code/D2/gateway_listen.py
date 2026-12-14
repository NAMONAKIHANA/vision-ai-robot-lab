"""로봇 게이트웨이(포트 8001)가 내보내는 메시지 가운데 평소에 없던 것만 보여 준다.

받기만 하고 아무것도 보내지 않는다. 로봇은 움직이지 않는다.
펜던트에서 프로그램을 열고 실행하는 동안 켜 두면, 그때 게이트웨이를 지나가는 명령이 보이는지 알 수 있다.

    python gateway_listen.py 192.168.3.88

Ctrl+C로 끝낸다. 보인 메시지는 같은 폴더의 gateway_log.jsonl에도 쌓인다.
"""

import json
import socket
import sys
import time
from pathlib import Path

PORT = 8001
SEP = b"\x0c"
LOG = Path(__file__).with_name("gateway_log.jsonl")
# 가만히 있을 때도 1초에 11번쯤 오는 주제. 값이 바뀔 때만 보여 주는 것은 WATCH에 따로 둔다.
QUIET = {
    "heartbeat", "status/safety", "motion/speed/ratio", "motion/joint/range", "motion/joint/speed",
    "monitor/robot", "monitor/io/safeguard", "monitor/io/configurable", "monitor/io/digital",
    "monitor/io/analog", "monitor/io/tool", "motion/joint/position", "motion/flange/position",
    "motion/tool/position",
}
WATCH = {"status/program", "status/robot", "status/operation"}


def main(ip: str) -> None:
    last: dict[str, str] = {}
    buf = b""
    with socket.create_connection((ip, PORT), 5) as s, LOG.open("a", encoding="utf-8") as log:
        s.settimeout(1)
        print(f"{ip}:{PORT} 연결됨. 받기만 한다. 펜던트를 조작해 보고 Ctrl+C로 끝낸다.")
        while True:
            try:
                chunk = s.recv(65536)
            except TimeoutError:
                continue
            if not chunk:
                print("로봇이 연결을 끊었다.")
                return
            *msgs, buf = (buf + chunk).split(SEP)
            for raw in msgs:
                if not raw.strip():
                    continue
                try:
                    msg = json.loads(raw)
                except ValueError:
                    msg = {"type": "(JSON 아님)", "data": raw.decode("utf-8", "replace")}
                topic = msg.get("type")
                data = msg.get("data")
                is_pub = isinstance(data, dict) and data.get("type") == "pub"
                if topic in QUIET and is_pub:
                    continue
                body = json.dumps(data.get("data") if is_pub else data, ensure_ascii=False)
                if topic in WATCH and is_pub and last.get(topic) == body:
                    continue
                last[topic] = body
                kind = "값 바뀜" if topic in WATCH and is_pub else "새 메시지"
                stamp = time.strftime("%H:%M:%S")
                print(f"{stamp} [{kind}] {topic} {json.dumps(data, ensure_ascii=False)[:600]}")
                log.write(json.dumps({"at": stamp, "msg": msg}, ensure_ascii=False) + "\n")
                log.flush()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("로봇 IP를 붙여 실행하세요. 예: python gateway_listen.py 192.168.3.88")
    try:
        main(sys.argv[1])
    except KeyboardInterrupt:
        print(f"끝. 기록: {LOG}")
    except OSError as e:
        raise SystemExit(f"연결 실패: {e}") from None
