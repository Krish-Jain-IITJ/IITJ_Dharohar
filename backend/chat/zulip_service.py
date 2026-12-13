import os
import zulip

TOPIC = "general"
_client = None


def client():
    global _client
    if _client is None:
        _client = zulip.Client(
            email=os.environ["ZULIP_EMAIL"],
            api_key=os.environ["ZULIP_API_KEY"],
            site=os.environ["ZULIP_SITE"],
        )
    return _client


def get_messages(channel, limit=50):
    res = client().get_messages({
        "anchor": "newest",
        "num_before": limit,
        "num_after": 0,
        "narrow": [
            {"operator": "stream", "operand": channel},
            {"operator": "topic", "operand": TOPIC},
        ],
        "apply_markdown": False,
    })
    if res.get("result") != "success":
        raise RuntimeError(res.get("msg", "Zulip error"))
    return [
        {
            "id": m["id"],
            "sender": m["sender_full_name"],
            "content": m["content"],
            "timestamp": m["timestamp"],
        }
        for m in res["messages"]
    ]


def post_message(channel, sender_name, text):
    res = client().send_message({
        "type": "stream",
        "to": channel,
        "topic": TOPIC,
        "content": f"**{sender_name}:** {text}",
    })
    if res.get("result") != "success":
        raise RuntimeError(res.get("msg", "Zulip error"))

def upload(file_obj):
    res = client().upload_file(file_obj)
    if res.get("result") != "success":
        raise RuntimeError(res.get("msg", "Zulip upload error"))
    return res.get("url") or res.get("uri")