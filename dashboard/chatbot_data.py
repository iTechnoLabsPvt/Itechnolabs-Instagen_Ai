available_templates = {
    'empty_chatbot' : 'Empty Project',
    # 'simple_chatbot' : 'Simple Chatbot',
    # 'document_chatbot' : 'Document Chatbot',
    # 'database_chatbot' : 'Database Chatbot'
}

mistral_models = { 
    "open-mistral-7b" : "mistral-tiny",
    "open-mixtral-8x7b" : "mistral-small-2312",
    "open-mixtral-8x22b" : "open-mixtral-8x22b-2404",
    "mistral-small-latest" : "mistral-small-2402",
    "mistral-medium-latest" : "mistral-medium-2312",
    "mistral-large-latest" : "mistral-large-latest"
}

open_ai_models = {
    "gpt-3.5-turbo-0125" : "gpt-3.5-turbo-0125",
    "gpt-3.5-turbo-1106" : "gpt-3.5-turbo-1106",
    "gpt-3.5-turbo-0613" : "gpt-3.5-turbo-0613",
    "gpt-4" : "gpt-4-0613",
    "gpt-4-32k" : "gpt-4-32k-0613",
    "gpt-4-turbo" : "gpt-4-turbo-2024-04-09",
    "gpt-4-turbo-preview" : "gpt-4-0125-preview",
}

# ^ name : api name ^

finetune_base_models = {
    "gpt-3.5-turbo-0125" : "gpt-3.5-turbo-0125",
    "gpt-3.5-turbo-1106" : "gpt-3.5-turbo-1106",
    "gpt-3.5-turbo-0613" : "gpt-3.5-turbo-0613",
    "huggingface-llm-mistral-7b" : "mistral-7b",
    "huggingface-llm-mixtral-8x7b" : "mixtral-8x7b"
}