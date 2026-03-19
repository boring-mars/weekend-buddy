def recommendation_card(recommendations: list[dict]) -> dict:
    elements = []
    for i, rec in enumerate(recommendations):
        elements.append({
            "tag": "div",
            "text": {
                "tag": "lark_md",
                "content": (
                    f"**{i+1}. {rec['title']}**\n"
                    f"{rec['description']}\n"
                    f"Best with: {rec['buddy_type']}  |  Cost: {rec['cost']}"
                )
            }
        })
        elements.append({
            "tag": "action",
            "actions": [
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "Pick this"},
                    "type": "primary",
                    "value": {"action": "pick_activity", "index": str(i)}
                }
            ]
        })
        elements.append({"tag": "hr"})

    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": "3 recommendations for you"},
            "template": "blue"
        },
        "elements": elements
    }


def invite_card(activity: dict, invite_message: str) -> dict:
    return {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": f"Confirmed: {activity['title']}"},
            "template": "green"
        },
        "elements": [
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": activity["description"]}
            },
            {"tag": "hr"},
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": "**Invite message (copy and send):**"}
            },
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"```\n{invite_message}\n```"}
            },
            {"tag": "hr"},
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "Start over"},
                        "type": "default",
                        "value": {"action": "restart"}
                    }
                ]
            }
        ]
    }
