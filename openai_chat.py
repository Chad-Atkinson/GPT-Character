# openai_chat.py
from openai import OpenAI
import tiktoken
import os
from rich import print

MODEL = "gpt-4o"
MAX_CONTEXT_TOKENS = 8000  # keep your current limit; raise if you switch models

def num_tokens_from_messages(messages, model=MODEL):
    """Returns the number of tokens used by a list of messages."""
    # Try model-specific encoding; fall back to a general one if needed
    try:
        encoding = tiktoken.encoding_for_model(model)
    except Exception:
        # fallback used for many GPT-4/3.5 style chats
        encoding = tiktoken.get_encoding("cl100k_base")

    num_tokens = 0
    for message in messages:
        num_tokens += 4  # <im_start>{role/name}\n{content}<im_end>\n
        for key, value in message.items():
            if not isinstance(value, str):
                value = str(value)
            num_tokens += len(encoding.encode(value))
            if key == "name":
                num_tokens -= 1  # role omitted if name is present
    num_tokens += 2  # every reply is primed with <im_start>assistant
    return num_tokens


class OpenAiManager:
    def __init__(self):
        self.chat_history = []  # Stores the entire conversation

        # Read API key from environment (no hardcoding)
        api_key = os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY_PROJECT")
        if not api_key:
            raise SystemExit(
                "Missing OpenAI API key. Set OPENAI_API_KEY (or OPENAI_API_KEY_PROJECT) in your environment."
            )

        self.client = OpenAI(api_key=api_key)

    # Asks a question with no chat history
    def chat(self, prompt=""):
        if not prompt:
            print("Didn't receive input!")
            return

        chat_question = [{"role": "user", "content": prompt}]
        if num_tokens_from_messages(chat_question) > MAX_CONTEXT_TOKENS:
            print("The length of this chat question is too large for the GPT model")
            return

        print("[yellow]\nAsking ChatGPT a question...")
        completion = self.client.chat.completions.create(
            model=MODEL,
            messages=chat_question,
        )
        openai_answer = completion.choices[0].message.content
        print(f"[green]\n{openai_answer}\n")
        return openai_answer

    # Asks a question that includes the full conversation history
    def chat_with_history(self, prompt=""):
        if not prompt:
            print("Didn't receive input!")
            return

        # Add our prompt
        self.chat_history.append({"role": "user", "content": prompt})

        # Enforce token budget
        print(f"[coral]Chat History has a current token length of {num_tokens_from_messages(self.chat_history)}")
        while num_tokens_from_messages(self.chat_history) > MAX_CONTEXT_TOKENS:
            # Skip index 0 if it’s the system message in your app; pop the oldest user/assistant pair first
            # Here we pop index 1 (after system) just like your original code
            if len(self.chat_history) > 1:
                self.chat_history.pop(1)
                print(f"Popped a message! New token length is: {num_tokens_from_messages(self.chat_history)}")
            else:
                break

        print("[yellow]\nAsking ChatGPT a question...")
        completion = self.client.chat.completions.create(
            model=MODEL,
            messages=self.chat_history,
            temperature=0.8,
        )

        answer_msg = completion.choices[0].message
        self.chat_history.append({"role": answer_msg.role, "content": answer_msg.content})
        openai_answer = answer_msg.content
        print(f"[green]\n{openai_answer}\n")
        return openai_answer


if __name__ == '__main__':
    openai_manager = OpenAiManager()

    # CHAT TEST
    chat_without_history = openai_manager.chat("Hey ChatGPT what is 2 + 2? But tell it to me as Yoda")

    # CHAT WITH HISTORY TEST
    FIRST_SYSTEM_MESSAGE = {"role": "system", "content": "Act like you are Captain Jack Sparrow from the Pirates of the Caribbean movie series!"}
    FIRST_USER_MESSAGE = {"role": "user", "content": "Ahoy there! Who are you, and what are you doing in these parts? Please give me a 1 sentence background on how you got here."}
    openai_manager.chat_history.append(FIRST_SYSTEM_MESSAGE)
    openai_manager.chat_history.append(FIRST_USER_MESSAGE)

    while True:
        new_prompt = input("\nType out your next question Jack Sparrow, then hit enter: \n\n")
        openai_manager.chat_with_history(new_prompt)
