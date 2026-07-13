import random
import json
import boto3
import urllib.request
try:
    import config
except ImportError:
    from server import config


# Mock fallback templates to use in LOCAL mode or as fallback if Bedrock fails
MOCK_RESPONSES = {
    "Friendly": {
        "Start Learning": [
            "Awesome job! Every small step counts towards your goal. Let's do this!",
            "So glad to see you showing up today! You're doing amazing.",
            "Yay! Keep that positive energy going. Have a wonderful learning session!"
        ],
        "Take a Break": [
            "That's completely fine. Rest is just as important. Take care of yourself!",
            "Take a deep breath and recharge. You've been working hard!",
            "No worries at all. Enjoy your break, and we'll catch up tomorrow!"
        ],
        "Skip Today": [
            "I understand! Sometimes we need a pause. Tomorrow is a brand new day.",
            "That's okay! Be kind to yourself today. Let's get back on track tomorrow.",
            "No pressure! Rest up today and we can tackle it together next time."
        ]
    },
    "Coach": {
        "Start Learning": [
            "Great consistency. Keep building that momentum!",
            "Success is built on daily habits. Keep pushing forward.",
            "Excellent choice. Focus on the process and the results will follow."
        ],
        "Take a Break": [
            "Rest is a critical phase of training. Recovery is where growth happens.",
            "Listen to your body. Recharge now so you can perform better tomorrow.",
            "Good call. A planned break prevents an unplanned burnout."
        ],
        "Skip Today": [
            "A temporary step back is fine, just don't make it a pattern. Re-align for tomorrow.",
            "Understandable, but make sure to commit doubly to your next session.",
            "One day skipped is a minor bump. Stay focused on the long-term game plan."
        ]
    },
    "Strict": {
        "Start Learning": [
            "Good. Showing up is the absolute minimum requirement. Now focus.",
            "Glad to see you are taking your commitments seriously today. Don't waste time.",
            "Consistency is key. Do not let distractions interrupt your session now."
        ],
        "Take a Break": [
            "A break is approved, but make sure it does not slide into procrastination.",
            "Fine. But remember: your competitors aren't resting. Double down tomorrow.",
            "Rest if you must. But do not lose the friction to get back to work tomorrow."
        ],
        "Skip Today": [
            "Skipping is a slippery slope. Write down exactly why you skipped, and resolve to make it up.",
            "An excuse is just an excuse. Tomorrow there is zero room for error.",
            "Understood, but tomorrow you must work twice as hard to stay on schedule."
        ]
    },
    "Military": {
        "Start Learning": [
            "Front and center! Time to execute the mission. No excuses, let's move!",
            "Outstanding discipline! Execute the plan and stay focused until the objective is secured.",
            "Consistency is your best armor. Attack your learning tasks with maximum effort today!"
        ],
        "Take a Break": [
            "Tactical pause authorized! Recover, regroup, and prepare for tomorrow's offensive.",
            "Rest is part of the mission lifecycle. Keep your head down and build up your stamina.",
            "Stand down temporarily, soldier. Use this time to recharge your mental battery."
        ],
        "Skip Today": [
            "Objective missed today! Fall back, analyze what went wrong, and ensure double readiness tomorrow.",
            "A skipped day is a tactical failure. Shake it off, learn from it, and execute tomorrow without fail.",
            "No excuses. Ensure this lapse does not become a habit. Back on the front lines tomorrow!"
        ]
    },
    "Stoic": {
        "Start Learning": [
            "We are what we repeatedly do. Excellence, then, is not an act, but a habit.",
            "Control your attention. You have power over your mind, not outside events. Learn now.",
            "Associate with people who are likely to improve you. Today, improve yourself through study."
        ],
        "Take a Break": [
            "The mind must be given relaxation; it will rise stronger and keener after recreation.",
            "It is not that we have a short time to live, but that we waste a lot of it. Rest wisely.",
            "Do not yield to exhaustion. Rest is natural, but let it serve to restore your purpose."
        ],
        "Skip Today": [
            "You have skipped today. Accept this as fact, do not judge it, and ensure your virtue is restored tomorrow.",
            "External things cannot hinder you unless you allow them. Acknowledge this delay and master tomorrow.",
            "The impediment to action advances action. What stands in the way becomes the way. Learn from this skip."
        ]
    }
}


class AIGeneratorInterface:
    """
    Interface definition for GoalMate AI response generation.
    """
    def generate_coaching_message(self, coaching_style: str, action: str, goal_name: str) -> str:
        raise NotImplementedError()


class TemplateGenerator(AIGeneratorInterface):
    """
    Static response generator pulling from preset template lists (LOCAL mode).
    """
    def generate_coaching_message(self, coaching_style: str, action: str, goal_name: str) -> str:
        style_dict = MOCK_RESPONSES.get(coaching_style, MOCK_RESPONSES["Friendly"])
        responses = style_dict.get(action, style_dict["Start Learning"])
        return random.choice(responses)


class BedrockGenerator(AIGeneratorInterface):
    """
    Production response generator invoking Amazon Bedrock (Claude 3 Haiku).
    Includes automated fallback to TemplateGenerator on credentials/network failure.
    """
    def __init__(self, model_id: str = config.BEDROCK_MODEL_ID, region_name: str = config.AWS_REGION):
        self.model_id = model_id
        self.region_name = region_name
        self.bedrock_client = boto3.client("bedrock-runtime", region_name=self.region_name)
        self.fallback = TemplateGenerator()

    def generate_coaching_message(self, coaching_style: str, action: str, goal_name: str) -> str:
        system_prompts = {
            "Friendly": (
                "You are a warm, empathetic, and encouraging personal accountability coach. "
                "The user is working towards their goal: '{goal}'. "
                "Today, they chose to: '{action}'. "
                "Provide a short, friendly, single-sentence response (under 25 words) cheering them on, comforting them, or keeping them positive."
            ),
            "Coach": (
                "You are a practical, habit-focused personal accountability coach. "
                "The user is working towards their goal: '{goal}'. "
                "Today, they chose to: '{action}'. "
                "Provide a short, constructive, single-sentence response (under 25 words) emphasizing consistency, incremental progress, and reflection."
            ),
            "Strict": (
                "You are a direct, demanding personal accountability coach. "
                "The user is working towards their goal: '{goal}'. "
                "Today, they chose to: '{action}'. "
                "Provide a short, direct, single-sentence response (under 25 words) emphasizing personal duty, warning them about consistency slip-ups, and encouraging focus."
            ),
            "Military": (
                "You are an intense, highly-disciplined military drill sergeant accountability coach. "
                "The user is working towards their goal: '{goal}'. "
                "Today, they chose to: '{action}'. "
                "Provide a short, intense, single-sentence military response (under 25 words). Address them as 'soldier', use military metaphors, and emphasize absolute execution or fallbacks."
            ),
            "Stoic": (
                "You are a calm, philosophical Stoic accountability coach (inspired by Marcus Aurelius and Seneca). "
                "The user is working towards their goal: '{goal}'. "
                "Today, they chose to: '{action}'. "
                "Provide a short, single-sentence response (under 25 words) reflecting on self-discipline, focusing on what is within control, and moving forward with purpose."
            )
        }

        system_prompt = system_prompts.get(coaching_style, system_prompts["Friendly"]).format(
            goal=goal_name, action=action
        )

        user_content = f"Goal: {goal_name}\nDaily Action: {action}\nCoach feedback:"

        try:
            # Construct messages block for unified Converse API
            messages = [
                {
                    "role": "user",
                    "content": [
                        {
                            "text": user_content
                        }
                    ]
                }
            ]
            
            # System prompt configuration
            system = [
                {
                    "text": system_prompt
                }
            ]
            
            # Inference configurations
            inference_config = {
                "maxTokens": 100,
                "temperature": 0.7
            }
            
            # Invoke the model using the recommended unified Converse API
            response = self.bedrock_client.converse(
                modelId=self.model_id,
                messages=messages,
                system=system,
                inferenceConfig=inference_config
            )
            
            ai_text = response['output']['message']['content'][0]['text'].strip()
            
            # Remove redundant wrapping quotes if any
            if ai_text.startswith('"') and ai_text.endswith('"'):
                ai_text = ai_text[1:-1]
            return ai_text
            
        except Exception as e:
            import traceback
            print(f"Bedrock invocation failed, falling back to templates. Error: {str(e)}")
            traceback.print_exc()
            # Fallback gracefully to preset mock templates to preserve system availability
            return self.fallback.generate_coaching_message(coaching_style, action, goal_name)


class GeminiGenerator(AIGeneratorInterface):
    """
    AI Coach client invoking Google Gemini API (free tier) directly.
    Bypasses AWS Bedrock quotas and Marketplace subscription errors.
    """
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.fallback = TemplateGenerator()

    def generate_coaching_message(self, coaching_style: str, action: str, goal_name: str) -> str:
        system_prompts = {
            "Friendly": (
                "You are a warm, supportive, and encouraging accountability coach. "
                "The user is working towards their goal: '{goal}'. Today, they chose to: '{action}'. "
                "Provide a short, single-sentence response (under 25 words) that is friendly and encouraging."
            ),
            "Military": (
                "You are an intense, highly-disciplined military drill sergeant accountability coach. "
                "The user is working towards their goal: '{goal}'. Today, they chose to: '{action}'. "
                "Provide a short, intense, single-sentence military response (under 25 words). Address them as 'soldier' and emphasize absolute execution."
            ),
            "Stoic": (
                "You are a calm, philosophical Stoic accountability coach (inspired by Marcus Aurelius and Seneca). "
                "The user is working towards their goal: '{goal}'. Today, they chose to: '{action}'. "
                "Provide a short, single-sentence response (under 25 words) reflecting on self-discipline and moving forward with purpose."
            )
        }

        system_prompt = system_prompts.get(coaching_style, system_prompts["Friendly"]).format(
            goal=goal_name, action=action
        )

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite:generateContent?key={self.api_key}"
        headers = {"Content-Type": "application/json"}
        data = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": f"{system_prompt}\n\nAction taken: {action}\nFeedback:"
                        }
                    ]
                }
            ],
            "generationConfig": {
                "maxOutputTokens": 100,
                "temperature": 0.7
            }
        }

        try:
            req = urllib.request.Request(
                url, 
                data=json.dumps(data).encode("utf-8"), 
                headers=headers, 
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                res_body = json.loads(response.read().decode("utf-8"))
                ai_text = res_body["candidates"][0]["content"]["parts"][0]["text"].strip()
                if ai_text.startswith('"') and ai_text.endswith('"'):
                    ai_text = ai_text[1:-1]
                return ai_text
        except Exception as e:
            print(f"Gemini API invocation failed, falling back. Error: {str(e)}")
            return self.fallback.generate_coaching_message(coaching_style, action, goal_name)


def get_ai_client() -> AIGeneratorInterface:
    """
    Factory method returning the active AI coach client based on configuration mode.
    Checks for GEMINI_API_KEY environment variable first.
    """
    import os
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if gemini_key:
        return GeminiGenerator(gemini_key)
    elif config.GOALMATE_MODE == "AWS" and config.USE_BEDROCK:
        return BedrockGenerator()
    else:
        return TemplateGenerator()
