
from openai import OpenAI
from stealth_ai.settings import OPENAI_API_KEY

class openAIChat:
    def __init__(self, model,temperature=None,max_tokens=None):
        """
        Initialize the openAIChat class.

        :param model: Name of the OpenAI model to use
        """
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.client = OpenAI(api_key=OPENAI_API_KEY)

    def send_message(self, session_chat_history, message,instructions=None, self_reflection=False, reflection_count=2):
        """
        Get a response from the OpenAI model.

        :param session_chat_history: History of the chat session
        :param message: The message to send to the model
        :param self_reflection: Whether to apply self-reflection or not
        :param reflection_count: Number of times to reflect the response back to OpenAI
        :return: The response from the model
        """



        session_chat_history.append({"role": "user", "content": message})

        # If self-reflection is enabled, reflect the response back to OpenAI for refinement
        if self_reflection:
            for i in range(reflection_count):
                completion = self.client.chat.completions.create(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    messages=[
                {"role": "system", "content": instructions},
                *session_chat_history, 
            ]
                )
                response = completion.choices[0].message.content
                if i == reflection_count - 1:
                    break
                # Append the entire conversation history, including the previous response
                session_chat_history.append({"role": "assistant", "content": response})

               
                session_chat_history.append({"role": "user", "content": "Try to provide more detailed explanations based on the previous response"})

            # Return the final refined response
            return response
        else:
            # If self-reflection is not enabled, get the response directly
            completion = self.client.chat.completions.create(
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                messages=[
                {"role": "system", "content": instructions},
                *session_chat_history, 
                {"role": "user", "content": message}
            ]
            )
            return completion.choices[0].message.content

