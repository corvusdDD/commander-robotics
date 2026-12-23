
import json
import urllib.request
import urllib.error


class LocalAIEngine:

    def __init__(
        self,
        model="qwen3:8b",
        base_url="http://localhost:11434"
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")

    def generate(self, task):

        url = self.base_url + "/api/chat"

        payload = {
            "model": self.model,
            "stream": False,
            "think": False,
            "format": "json",
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are the local AI engine "
                        "of Commander Robotics. "
                        "Only use facts provided by the user. "
                        "Do not invent events or claim "
                        "that physical operations were executed. "
                        "Human approval is required for "
                        "industrial safety actions."
                    )
                },
                {
                    "role": "user",
                    "content": task
                }
            ]
        }

        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=120
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            content = result["message"]["content"]

            return json.loads(content)

        except urllib.error.URLError as error:
            raise RuntimeError(
                f"Ollama connection failed: {error}"
            )

        except (KeyError, json.JSONDecodeError) as error:
            raise RuntimeError(
                f"Invalid Ollama response: {error}"
            )


if __name__ == "__main__":

    engine = LocalAIEngine()

    task = (
        "Convert this information into JSON: "
        "area is Zone 3, temperature is 85 Celsius, "
        "normal minimum is 20, maximum is 60. "
        "Return fields area, temperature_c, "
        "normal_min_c, normal_max_c."
    )

    print("COMMANDER LOCAL ENGINE TEST")
    print(engine.generate(task))
