import json
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request, Response
from agent import get_session, reset_session, run_agent, generate_invite
from feishu import send_text, send_card
from cards import recommendation_card, invite_card

app = FastAPI()

_processed_events: set[str] = set()


@app.post("/webhook")
async def webhook(request: Request):
    body = await request.json()

    if body.get("type") == "url_verification":
        return {"challenge": body.get("challenge")}

    event_id = body.get("header", {}).get("event_id", "")
    if event_id and event_id in _processed_events:
        return Response(status_code=200)
    if event_id:
        _processed_events.add(event_id)

    header = body.get("header", {})
    event_type = header.get("event_type", "")

    # Card button callback
    if event_type == "card.action.trigger":
        event = body.get("event", {})
        action = event.get("action", {})
        value = action.get("value", {})
        open_id = event.get("operator", {}).get("open_id", "")
        action_name = value.get("action", "")

        session = get_session(open_id)

        if action_name == "pick_activity":
            index = int(value.get("index", 0))
            recs = session.get("recommendations", [])
            if not recs:
                await send_text(open_id, "No recommendations found. Start a new conversation.")
                return Response(status_code=200)
            activity = recs[index]
            await send_text(open_id, "Generating your invite message...")
            invite_msg = await generate_invite(activity, session["prefs"])
            await send_card(open_id, invite_card(activity, invite_msg))

        elif action_name == "restart":
            reset_session(open_id)
            await send_text(open_id, "Sure, let's start over. What are you thinking for this weekend?")

        return Response(status_code=200)

    # Text message handler
    event = body.get("event", {})

    if event_type == "im.message.receive_v1":
        msg = event.get("message", {})
        sender = event.get("sender", {})
        open_id = sender.get("sender_id", {}).get("open_id", "")

        if msg.get("chat_type") != "p2p" or msg.get("message_type") != "text":
            return Response(status_code=200)

        if sender.get("sender_type") != "user":
            return Response(status_code=200)

        content = json.loads(msg.get("content", "{}"))
        text = content.get("text", "").strip()

        result_type, result = await run_agent(open_id, text)

        if result_type == "card":
            await send_card(open_id, recommendation_card(result))
        else:
            await send_text(open_id, result)

    return Response(status_code=200)
