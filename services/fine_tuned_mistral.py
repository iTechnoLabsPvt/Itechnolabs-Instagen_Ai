import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from stealth_ai.settings import (
    AWS_ACCESS_KEY,
    AWS_REGION_NAME,
    AWS_SECRET_KEY
)
from boto3 import Session as BotoSession
import json

class FineTunedMistralAIChat:
    def __init__(self, endpoint_name, temperature=None, max_tokens=None):
        self.endpoint_name = endpoint_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.aws_creds = {
            "aws_access_key_id": AWS_ACCESS_KEY,
            "aws_secret_access_key": AWS_SECRET_KEY,
            "region_name": AWS_REGION_NAME
        }
        self.boto3_session = BotoSession(**self.aws_creds)
        self.sagemaker_runtime = self.boto3_session.client('sagemaker-runtime')

    def invoke_endpoint(self, inputs):
        # Join the inputs list into a single string
        # inputs_str = "\n".join([f"{msg['role']}: {msg['content']}" for msg in inputs])

        payload = {
            "inputs": inputs,
            "parameters": {
                "temperature": self.temperature,
                "max_new_tokens": self.max_tokens,
                "return_full_text": True,
            }
        }

        payload_json = json.dumps(payload)

        response = self.sagemaker_runtime.invoke_endpoint(
            EndpointName=self.endpoint_name,
            Body=payload_json,
            ContentType='application/json'
        )

        result = json.loads(response['Body'].read().decode())
        return result

    def send_message(self, session_chat_history, message, instructions=None, self_reflection=False, reflection_count=2):
        session_chat_history.append({"role": "user", "content": message})

        if self_reflection:
            for i in range(reflection_count):
                chat_history_input = [
                    {"role": "system", "content": instructions} if instructions else {"role": "system", "content": "You are a helpful chatbot"},
                    *session_chat_history
                ]
                chat_response = self.invoke_endpoint(chat_history_input)
                response = chat_response[0].get("generated_text", "") if chat_response else ""

                if i == reflection_count - 1:
                    break

                session_chat_history.append({"role": "assistant", "content": response})
                session_chat_history.append({"role": "user", "content": "Try to provide more detailed explanations based on the previous response"})
        else:

            chat_history_input = [
                {"role": "system", "content": instructions} if instructions else {"role": "system", "content": "You are a helpful chatbot"},
                *session_chat_history,
                {"role": "user", "content": message}
            ]
            chat_response = self.invoke_endpoint(message)
            response = chat_response[0].get("generated_text", "")[len(message):] if chat_response else ""

        return response
