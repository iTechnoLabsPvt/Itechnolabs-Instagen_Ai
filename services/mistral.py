from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage
from stealth_ai.settings import MISTRAL_API_KEY

class MistralAIChat:
    def __init__(self, model,temperature=None,max_tokens=None):
        self.model = model
        self.client = MistralClient(api_key=MISTRAL_API_KEY)
        self.temperature = temperature
        self.max_tokens = max_tokens

    def send_message(self, session_chat_history, message,instructions=None ,self_reflection=False, reflection_count=2):
        """
        Send a chat message to MistralAI and get the response.

        :param session_chat_history: The session chat history to provide context.
        :param message: Message to send to MistralAI.
        :param self_reflection: Whether to apply self-reflection or not.
        :param reflection_count: Number of times to reflect the response back to MistralAI.
        :return: Response from MistralAI.
        """
        # Append user's message to session chat history
   
        session_chat_history.append(ChatMessage(role="user", content=message))

        if self_reflection:
            # Apply self-reflection
            for i in range(reflection_count):
                # Call MistralAI with entire conversation history
                chat_response = self.client.chat(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    messages = [
            ChatMessage(role="system", content=instructions),
            *session_chat_history,
        ]
                )

                # Get response from MistralAI
                response = chat_response.choices[0].message.content
                if i == reflection_count - 1:
                    break

                # Append MistralAI's response to session chat history
                session_chat_history.append(ChatMessage(role="assistant", content=response))
                session_chat_history.append(ChatMessage(role="user",content= "Try to provide more detailed explanations based on the previous response"))
           
        else:
            # Call MistralAI with only the user's message
            chat_response = self.client.chat(
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                messages = [
            ChatMessage(role="system", content=instructions) if instructions else ChatMessage(role="system", content="you are helpful chatbot"),
            *session_chat_history,
            ChatMessage(role="user", content=message)
        ]
            )
            response = chat_response.choices[0].message.content

        return response

