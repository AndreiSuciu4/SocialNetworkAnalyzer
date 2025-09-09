from google import genai

from utils.constants import GeminiConstants


class TweetGenerator:
    def __init__(self):
        self.__client = genai.Client(api_key=GeminiConstants.API_KEY)

    def generate_tweet_content(self, query):
        response = self.__client.models.generate_content(
            model="gemini-2.0-flash",
            contents=f"Give me a short example of twitter text regarding: {query}. Only an option without emoticons and others strange characters, please",
        )

        return response.text
