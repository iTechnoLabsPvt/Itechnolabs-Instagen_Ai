import json
from urllib.parse import parse_qs
import ast
import django
from channels.generic.websocket import AsyncWebsocketConsumer
from django.db.models import Sum
from langchain.agents import Tool
from langchain_core.messages import AIMessage
from langchain_core.runnables import (
    Runnable,
)
from langchain_mistralai.chat_models import ChatMistralAI
from langchain_openai import ChatOpenAI

from services.fine_tuned_mistral import FineTunedMistralAIChat
from services.mistral import MistralAIChat
from services.open_ai import openAIChat
from services.qdrant_rag import QAChatbot
from services.sql_agent_llmchain import SQLAgentExecutor
from services.zendesk import TicketHandler
from stealth_ai.settings import FREE_PLAN_NO_OF_RUNS, MISTRAL_API_KEY, OPENAI_API_KEY, BASE_DIR

django.setup()

from langchain_community.chat_message_histories import ChatMessageHistory  # noqa: E402
import markdown
from dashboard.models import ChatBotModel  # noqa: E402
from services.sql_graph import SQLAgentGraphExecutor  # noqa: E402
from services.utils import generate_zendesk_auth_token  # noqa: E402
from chatbot.utils import contains_html_tags
from services.serp_api import perform_google_search

class ChatBotConsumer(AsyncWebsocketConsumer):
        
    chatbot = None
    from_api = False
    default_models = {}

    async def connect(self):
        try:
            with open(BASE_DIR / 'config.json') as fp:
                self.default_models = json.load(fp)
                
            query_params = parse_qs(self.scope["query_string"].decode())
            self.chatbot_uuid = query_params.get("uuid", [""])[0]
            self.from_api = query_params.get("from_api", [""])[0] == "true"
            
            try:
                self.chatbot = ChatBotModel.objects.get(uuid=self.chatbot_uuid)
            except ChatBotModel.DoesNotExist:
                print(f"ChatBotModel not found for UUID: {self.chatbot_uuid}")
                response = {
                    "message": f"ChatBotModel not found for UUID: {self.chatbot_uuid}"
                }
                await self.send(text_data=json.dumps(response))
                return await self.close()

            print(
                f"WebSocket connection established for chatbot with UUID: {self.chatbot_uuid}"
            )

            self.session_chat_history = []
            self.steps = self.chatbot.chatbot_pipeline
            self.current_step = -1
            nodes_data = self.chatbot.nodes_data

            self.zendesk_config = {
                "prompt": nodes_data.get("zandesk_details", {}).get("prompt"),
                "email": nodes_data.get("zandesk_details", {}).get("email"),
                "api_token": nodes_data.get("zandesk_details", {}).get("api_token"),
                "subdomain": nodes_data.get("zandesk_details", {}).get("subdomain"),
            }

            self.serp_api_config = {
                "no_of_results" : nodes_data.get("serp_api_details", {}).get("no_of_results"),

            }

            if self.zendesk_config["email"] and self.zendesk_config["api_token"]:
                self.zendesk_config["auth_token"] = generate_zendesk_auth_token(
                    self.zendesk_config["email"], self.zendesk_config["api_token"]
                )

            self.open_ai_config = {
                "prompt": nodes_data.get("openai_llm_details", {}).get("prompt"),
                "instructions": nodes_data.get("openai_llm_details", {}).get(
                    "instructions", ""
                )
                if nodes_data.get("openai_llm_details", {}).get("instructions", "")
                else "",
                "self_reflection": nodes_data.get("openai_llm_details", {}).get(
                    "self_reflection", ""
                ),
                "temperature": nodes_data.get("openai_llm_details", {}).get(
                    "temperature", None
                ),
                "max_tokens": int(
                    nodes_data.get("openai_llm_details", {}).get("max_token", "0")
                )
                if nodes_data.get("openai_llm_details", {}).get("max_token", None)
                else None,
                "model": self.default_models["default_openai_model"]
                if nodes_data.get("openai_llm_details", {}).get("model") in [None, ""]
                else nodes_data.get("openai_llm_details", {}).get("model"),
            }

            if self.open_ai_config["temperature"]:
                self.open_ai_config["temperature"] = round(
                    float(self.open_ai_config["temperature"]) / 100, 1
                )

            self.open_ai_ft_config = {
                "prompt": nodes_data.get("openai_ft_llm_details", {}).get("prompt"),
                "instructions": nodes_data.get("openai_ft_llm_details", {}).get(
                    "instructions", ""
                )
                if nodes_data.get("openai_ft_llm_details", {}).get("instructions", "")
                else "",
                "self_reflection": nodes_data.get("openai_ft_llm_details", {}).get(
                    "self_reflection", ""
                ),
                "temperature": nodes_data.get("openai_ft_llm_details", {}).get(
                    "temperature", None
                ),
                "max_tokens": int(
                    nodes_data.get("openai_ft_llm_details", {}).get("max_token", None)
                )
                if nodes_data.get("openai_ft_llm_details", {}).get("max_token", None)
                else None,
                "model": self.default_models["default_openai_model"]
                if nodes_data.get("openai_ft_llm_details", {}).get("model")
                in [None, ""]
                else nodes_data.get("openai_ft_llm_details", {}).get("model"),
            }

            if self.open_ai_ft_config["temperature"]:
                self.open_ai_ft_config["temperature"] = round(
                    float(self.open_ai_ft_config["temperature"]) / 100, 1
                )

            self.mistral_ai_config = {
                "prompt": nodes_data.get("mistral_llm_details", {}).get("prompt"),
                "instructions": nodes_data.get("mistral_llm_details", {}).get(
                    "instructions", ""
                )
                if nodes_data.get("mistral_llm_details", {}).get("instructions", "")
                else "",
                "self_reflection": nodes_data.get("mistral_llm_details", {}).get(
                    "self_reflection", ""
                ),
                "temperature": nodes_data.get("mistral_llm_details", {}).get(
                    "temperature", None
                ),
                "max_tokens": int(
                    nodes_data.get("mistral_llm_details", {}).get("max_token", "0")
                )
                if nodes_data.get("mistral_llm_details", {}).get("max_token", None)
                else None,
                "model": self.default_models["default_mistral_model"]
                if nodes_data.get("mistral_llm_details", {}).get("model") in [None, ""]
                else nodes_data.get("mistral_llm_details", {}).get("model"),
            }

            if self.mistral_ai_config["temperature"]:
                self.mistral_ai_config["temperature"] = round(
                    float(self.mistral_ai_config["temperature"]) / 100, 1
                )

            self.mistral_ai_ft_config = {
                "prompt": nodes_data.get("mistral_ft_llm_details", {}).get("prompt"),
                "instructions": nodes_data.get("mistral_ft_llm_details", {}).get(
                    "instructions", ""
                )
                if nodes_data.get("mistral_ft_llm_details", {}).get("instructions", "")
                else "",
                "self_reflection": nodes_data.get("mistral_ft_llm_details", {}).get(
                    "self_reflection", ""
                ),
                "temperature": nodes_data.get("mistral_ft_llm_details", {}).get(
                    "temperature", None
                ),
                "max_tokens": int(
                    nodes_data.get("mistral_ft_llm_details", {}).get("max_token", "0")
                )
                if nodes_data.get("mistral_ft_llm_details", {}).get("max_token", None)
                else None,
                "model": self.default_models["default_mistral_model"]
                if nodes_data.get("mistral_ft_llm_details", {}).get("model")
                in [None, ""]
                else nodes_data.get("mistral_ft_llm_details", {}).get("model"),
            }

            if self.mistral_ai_ft_config["temperature"]:
                self.mistral_ai_ft_config["temperature"] = round(
                    float(self.mistral_ai_ft_config["temperature"]) / 100, 1
                )

            db_details = nodes_data.get("db_details", {})
            self.db_uri = (
                (
                    f"mysql://{db_details.get('db_username')}:{db_details.get('db_password')}@"
                    f"{db_details.get('db_host')}:{db_details.get('db_port')}/{db_details.get('db_name')}"
                )
                if db_details
                else None
            )

            self.url_result = ""
            self.open_ai_result = ""
            self.open_ai_ft_result = ""
            self.mistral_ai_result = ""
            self.mistral_ai_ft_result = ""
            self.google_result = ""
            self.document_result = ""
            self.sql_result = ""

            self.message_history = ChatMessageHistory()
            self.llm = ChatOpenAI(
                model=self.default_models["default_openai_model"], temperature=0, openai_api_key=OPENAI_API_KEY
            )
            await self.accept()

        except Exception as e:
            print("An error occurred during WebSocket connection:", e)
            response = {"message": f"Error : {e}"}
            await self.send(text_data=json.dumps(response))

        else:
            try:
                total_runs = ChatBotModel.objects.filter(
                    chatbot_of=self.chatbot.chatbot_of
                ).aggregate(total_runs=Sum("no_of_runs"))["total_runs"]
                total_runs = total_runs or 0

                if (
                    not self.chatbot.chatbot_of.have_subscription
                    and total_runs >= FREE_PLAN_NO_OF_RUNS
                ):  # for free plan runs are 100, change accordingly
                    response = {
                        "message": '<span class="font-bold text-danger">Chatbot RUN Quote exceeded for this month</span>'
                    }
                    await self.send(text_data=json.dumps(response))
                    return await self.close()

                if (
                    self.chatbot.chatbot_of.have_subscription
                    and self.chatbot.chatbot_of.subscription
                    and total_runs >= self.chatbot.chatbot_of.subscription.no_of_runs
                ):
                    response = {
                        "message": '<span class="font-bold text-danger">Chatbot RUN Quote exceeded for this month</span>'
                    }
                    await self.send(text_data=json.dumps(response))
                    return await self.close()

                #comment this to stop sending a initial message from websocket.
                
                if not self.from_api:  # Only send the initialization message if not from API
                    # response = {"message": f"Chatbot initialized with {self.open_ai_config['model']} and {self.mistral_ai_config['model']}"}
                    name = (
                        self.chatbot.chatbot_info["interface_name"]
                        if (
                            self.chatbot.chatbot_info
                            and isinstance(self.chatbot.chatbot_info, dict)
                            and "interface_name" in self.chatbot.chatbot_info
                        )
                        else self.chatbot.chatbot_name
                    )
                    response = {
                        "message": f"Hi I am <b>{name or 'Instagen Ai'}</b>, How can i help you today ?"
                    }
                    await self.send(text_data=json.dumps(response))
            except Exception as ex:
                response = {
                    "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
                }
                await self.send(text_data=json.dumps(response))
                
    # Function to call different tools
    def call_tools(self, msg: AIMessage) -> Runnable:
        """Simple sequential tool calling helper."""
        tool_map = {tool.name: tool for tool in self.tools}
        tool_calls = msg.tool_calls.copy()
        for tool_call in tool_calls:
            tool_call["output"] = tool_map[tool_call["name"]].invoke(self.input_data)
        return tool_calls

    # Pipeline processing
    async def receive(self, text_data):  # entry point of chat
        try:
            total_runs = ChatBotModel.objects.filter(
                chatbot_of=self.chatbot.chatbot_of
            ).aggregate(total_runs=Sum("no_of_runs"))["total_runs"]
            total_runs = total_runs or 0

            if (
                not self.chatbot.chatbot_of.have_subscription
                and total_runs >= FREE_PLAN_NO_OF_RUNS
            ):
                response = {
                    "message": '<span class="font-bold text-danger">Chatbot RUN Quote exceeded for this month</span>'
                }
                await self.send(text_data=json.dumps(response))
                return await self.close()

            if (
                self.chatbot.chatbot_of.have_subscription
                and self.chatbot.chatbot_of.subscription
                and total_runs >= self.chatbot.chatbot_of.subscription.no_of_runs
            ):
                response = {
                    "message": '<span class="font-bold text-danger">Chatbot RUN Quote exceeded for this month</span>'
                }
                await self.send(text_data=json.dumps(response))
                return await self.close()

            self.current_step += 1
            # try:
            current_step = self.steps[self.current_step]

            if isinstance(current_step, list):
                await self.process_parallel_steps(current_step)
            else:
                await self.process_step(current_step, text_data)
        
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_parallel_steps(self, steps):
        try:
            output = ""
            for step in steps:
                call_receive = False
                if step == "url":
                    output += await self.process_scrapped_url(call_receive=call_receive)
                elif step == "document":
                    output += await self.process_document(call_receive=call_receive)
                elif step == 'google_search':
                    output += await self.process_serp_api(call_receive=call_receive)
                elif step == "mysql":
                    if "zendesk" in self.steps:
                        output += await self.process_database_queries(
                            call_receive=call_receive
                        )
                    else:
                        output += await self.process_sql_graph(call_receive=call_receive)

                elif step == "openai_llm":
                    if "zendesk" in self.steps:
                        self.zendesk_prompt = (
                            self.open_ai_config["instructions"]
                            + "\n"
                            + self.open_ai_config["prompt"]
                            if self.open_ai_config["instructions"]
                            else self.open_ai_config["prompt"]
                        )

                        
                        self.llm = ChatOpenAI(
                            model=self.open_ai_config["model"],
                            openai_api_key=OPENAI_API_KEY,
                            temperature=self.open_ai_config["temperature"] if self.open_ai_config["temperature"] else 0.7,
                            max_tokens=self.open_ai_config["max_tokens"],
                        )
                    else:
                        output += await self.process_openAI(call_receive=call_receive)
                elif step == "openai_ft_llm":
                    if "zendesk" in self.steps:
                        self.zendesk_prompt = (
                            self.open_ai_ft_config["instructions"]
                            + "\n"
                            + self.open_ai_ft_config["prompt"]
                            if self.open_ai_ft_config["instructions"]
                            else self.open_ai_ft_config["prompt"]
                        )
                        self.llm = ChatOpenAI(
                            model=self.open_ai_ft_config["model"],
                            openai_api_key=OPENAI_API_KEY,
                            temperature=self.open_ai_ft_config["temperature"] if self.open_ai_ft_config["temperature"] else 0.7,
                            max_tokens=self.open_ai_ft_config["max_tokens"],
                        )
                    else:
                        output += await self.process_fineTunedOpenAI(
                            call_receive=call_receive
                        )
                elif step == "mistral_llm":
                    if "zendesk" in self.steps:
                        self.zendesk_prompt = (
                            self.mistral_ai_config["instructions"]
                            + "\n"
                            + self.mistral_ai_config["prompt"]
                            if self.mistral_ai_config["instructions"]
                            else self.mistral_ai_config["prompt"]
                        )
                        self.llm = ChatMistralAI(
                            model=self.mistral_ai_config["model"],
                            api_key=MISTRAL_API_KEY,
                            temperature=self.mistral_ai_config["temperature"] if self.mistral_ai_config["temperature"] else 0.7,
                            max_tokens=self.mistral_ai_config["max_tokens"],
                        )
                    else:
                        output += await self.process_mistralAI(call_receive=call_receive)
                elif step == "mistral_ft_llm":
                    if "zendesk" in self.steps:
                        self.zendesk_prompt = (
                            self.mistral_ai_ft_config["instructions"]
                            + "\n"
                            + self.mistral_ai_ft_config["prompt"]
                            if self.mistral_ai_ft_config["instructions"]
                            else self.mistral_ai_ft_config["prompt"]
                        )
                        self.llm = ChatMistralAI(
                            model=self.mistral_ai_ft_config["model"],
                            api_key=MISTRAL_API_KEY,
                            temperature=self.mistral_ai_ft_config["temperature"] if self.mistral_ai_ft_config["temperature"] else 0.7,
                            max_tokens=self.mistral_ai_ft_config["max_tokens"],
                        )
                    else:
                        output += await self.process_fineTunedMistralAI(
                            call_receive=call_receive
                        )
                elif step == "zendesk":
                    await self.process_zendesk(call_receive=call_receive)
            await self.receive(output)
        
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_step(
        self, step, text_data=None, increment_step=True, call_receive=True
    ):
        try:
            if step == "input":
                await self.process_input(text_data, call_receive=call_receive)
            elif step == "url":
                await self.process_scrapped_url(call_receive=call_receive)
            elif step == "document":
                await self.process_document(call_receive=call_receive)
            elif step == 'google_search':
                await self.process_serp_api(call_receive=call_receive)
            elif step == "mysql":
                if "zendesk" in self.steps:
                    await self.process_database_queries(call_receive=call_receive)
                else:
                    await self.process_sql_graph(call_receive=call_receive)
            elif step == "openai_llm":
                self.response = text_data
                if "zendesk" in self.steps:
                    self.zendesk_prompt = (
                        self.open_ai_config["instructions"]
                        + "\n"
                        + self.open_ai_config["prompt"]
                        if self.open_ai_config["instructions"]
                        else self.open_ai_config["prompt"]
                    )

                    self.llm = ChatOpenAI(
                        model=self.open_ai_config["model"],
                        openai_api_key=OPENAI_API_KEY,
                        temperature=self.open_ai_config["temperature"] if self.open_ai_config["temperature"] else 0.7,
                        max_tokens=self.open_ai_config["max_tokens"],
                    )
                    await self.receive("")
                else:
                    await self.process_openAI(call_receive=call_receive)
            elif step == "openai_ft_llm":
                self.response = text_data
                if "zendesk" in self.steps:
                    self.zendesk_prompt = (
                        self.open_ai_ft_config["instructions"]
                        + "\n"
                        + self.open_ai_ft_config["prompt"]
                        if self.open_ai_ft_config["instructions"]
                        else self.open_ai_ft_config["prompt"]
                    )
                    self.llm = ChatOpenAI(
                        model=self.open_ai_ft_config["model"],
                        openai_api_key=OPENAI_API_KEY,
                        temperature=self.open_ai_ft_config["temperature"] if self.open_ai_ft_config["temperature"] else 0.7,
                        max_tokens=self.open_ai_ft_config["max_tokens"],
                    )
                    await self.receive("")
                else:
                    await self.process_fineTunedOpenAI(call_receive=call_receive)
            elif step == "mistral_llm":
                self.response = text_data
                if "zendesk" in self.steps:
                    self.zendesk_prompt = (
                        self.mistral_ai_config["instructions"]
                        + "\n"
                        + self.mistral_ai_config["prompt"]
                        if self.mistral_ai_config["instructions"]
                        else self.mistral_ai_config["prompt"]
                    )
                    self.llm = ChatMistralAI(
                        model=self.mistral_ai_config["model"],
                        api_key=MISTRAL_API_KEY,
                        temperature=self.mistral_ai_config["temperature"] if self.mistral_ai_config["temperature"] else 0.7,
                        max_tokens=self.mistral_ai_config["max_tokens"],
                    )
                    await self.receive("")
                else:
                    await self.process_mistralAI(call_receive=call_receive)

            elif step == "mistral_ft_llm":
                self.response = text_data
                if "zendesk" in self.steps:
                    self.zendesk_prompt = (
                        self.mistral_ai_ft_config["instructions"]
                        + "\n"
                        + self.mistral_ai_ft_config["prompt"]
                        if self.mistral_ai_config["instructions"]
                        else self.mistral_ai_ft_config["prompt"]
                    )
                    self.llm = ChatMistralAI(
                        model=self.mistral_ai_ft_config["model"],
                        api_key=MISTRAL_API_KEY,
                        temperature=self.mistral_ai_ft_config["temperature"] if self.mistral_ai_ft_config["temperature"] else 0.7,
                        max_tokens=self.mistral_ai_ft_config["max_tokens"],
                    )
                    await self.receive("")
                else:
                    await self.process_fineTunedMistralAI(call_receive=call_receive)
            elif step == "zendesk":
                await self.process_zendesk(call_receive=call_receive)
            elif step == "output":
                if isinstance(text_data,str) and '"message":' in text_data:
                    try:
                        text = ast.literal_eval(text_data)
                        if isinstance(text, dict) and 'message' in text:
                            self.output = text['message']
                        if isinstance(text_data, dict) and 'message' in text_data:
                            self.output = text_data['message']
                    except Exception as e:
                        print(e)
                else:
                    self.output = text_data
                
                await self.process_output(call_receive=call_receive)

        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))
            
    # Processing input
    async def process_input(self, text_data, call_receive=True):
        try:
            text_data_json = json.loads(text_data)
            message = text_data_json["message"]
            self.input_data = message
            if call_receive:
                await self.receive(text_data)
            else:
                return text_data
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    # Combined tools for graph and SQL generation
    async def process_sql_graph(self, call_receive=True):
        
        try:
            self.tools = []
            sql_query_executor = SQLAgentExecutor(self.db_uri, model=self.default_models["sqlagent_open_ai_model"])
            sql_graph_generator = SQLAgentGraphExecutor(self.db_uri,model=self.default_models["sqlagent_open_ai_model"])
            self.tools.append(
                Tool.from_function(
                    func=sql_query_executor.execute_query,
                    name="sql",
                    description="Agent to execute SQL query and give results, it is usefull for getting general and complex question related to database queries.",
                )
            )
            self.tools.append(
                Tool.from_function(
                    func=sql_graph_generator.execute_query,
                    name="data_analysis",
                    description="Data Visualizer agent which generated multiple types of charts and graphs like bar chart, line chart, pie chart, trend chart show distribution, presentation of data in visual way.",
                )
            )

            llm_with_tools = self.llm.bind_tools(self.tools)
            chain = llm_with_tools | self.call_tools
            self.response = chain.invoke(self.input_data + ". Make sure to choose the appropriate agent as per user query, if user ased to show me graph, create chart, generate charts or graph always executes {sql_graph_generator} else if you asked for general information use {sql_query_executor}")
            self.sql_result = self.response[0]["output"] if self.response else "No relevant information is available"
            if call_receive:
                await self.receive(
                    self.sql_result
                )
            else:
                return self.sql_result
        
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    # process database queries
    async def process_database_queries(self, call_receive=True):
        try:
            sql_agent_executor = SQLAgentExecutor(self.db_uri)
            self.sql_result = sql_agent_executor.execute_query(self.input_data)
            if call_receive:
                await self.receive(self.sql_result)
            else:
                return self.sql_result
        
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    # Document processor
    async def process_document(self, call_receive=True):
        try:
            qa_bot = QAChatbot()
            collection_name = f"chatbot_{self.chatbot_uuid}_docs_collection"
            self.matched_text = qa_bot.query_index(self.input_data, collection_name)
            self.document_result = self.matched_text
            if call_receive:
                await self.receive(self.matched_text)
            else:
                return self.matched_text
        
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    # URL processor
    async def process_scrapped_url(self, call_receive=True):
        try:
            qa_bot = QAChatbot()
            collection_name = f"chatbot_{self.chatbot_uuid}_url_collection"
            self.matched_text = qa_bot.query_index(self.input_data, collection_name)
            self.url_result = self.matched_text
            if call_receive:
                await self.receive(self.matched_text)
            else:
                return self.matched_text
        
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_openAI(self, call_receive=True):
        
        try:
            if "mysql" in self.steps and self.sql_result.lstrip().startswith('<img src="data:image'):
                if call_receive:
                    await self.receive(self.sql_result)
                else:
                    return self.sql_result
            else:
                prompt = self.process_prompt(self.open_ai_config["prompt"])
                temperature = self.open_ai_config["temperature"]
                max_tokens = self.open_ai_config["max_tokens"]
                instructions = self.open_ai_config["instructions"]
                self_reflection = self.open_ai_config["self_reflection"]
                model = self.open_ai_config["model"]

                # prompt += "\n\nAlways give me response in html tags so i can post it in my chatbot and make the text more beautiful.Don't include whole html as the chatbot is alrey inside html, suppose you are sharing me a list of ietms, share them in list tag, if your are sharing some important key points keep those key points in bold tag and similarly other basic typography tags for text representation."
                open_ai = openAIChat(
                    model=model, temperature=temperature, max_tokens=max_tokens
                )
                self.open_ai_response = open_ai.send_message(
                    self.session_chat_history,
                    prompt,
                    instructions,
                    self_reflection=self_reflection,
                )
                self.open_ai_result = self.open_ai_response
                if call_receive:
                    await self.receive(self.open_ai_response)
                else:
                    return self.open_ai_response
            
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_fineTunedOpenAI(self, call_receive=True):
        
        try:
            if "mysql" in self.steps and self.sql_result.lstrip().startswith('<img src="data:image'):
                if call_receive:
                    await self.receive(self.sql_result)
                else:
                    return self.sql_result
            else:
                prompt = self.process_prompt(self.open_ai_ft_config["prompt"])
                temperature = self.open_ai_ft_config["temperature"]
                max_tokens = self.open_ai_ft_config["max_tokens"]
                instructions = self.open_ai_ft_config["instructions"]
                self_reflection = self.open_ai_ft_config["self_reflection"]
                model = self.open_ai_ft_config["model"]
                open_ai_ft = openAIChat(
                    model=model, temperature=temperature, max_tokens=max_tokens
                )
                self.open_ai_ft_response = open_ai_ft.send_message(
                    self.session_chat_history,
                    prompt,
                    instructions,
                    self_reflection=self_reflection,
                )
                self.open_ai_ft_result = self.open_ai_ft_response
                if call_receive:
                    await self.receive(self.open_ai_ft_response)
                else:
                    return self.open_ai_ft_response

        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_mistralAI(self, call_receive=True):
        
        try:
            if "mysql" in self.steps and self.sql_result.lstrip().startswith('<img src="data:image'):
                if call_receive:
                    await self.receive(self.sql_result)
                else:
                    return self.sql_result
            else:
                
                prompt = self.process_prompt(self.mistral_ai_config["prompt"])
                temperature = self.mistral_ai_config["temperature"]
                max_tokens = self.mistral_ai_config["max_tokens"] or 500
                instructions = self.mistral_ai_config["instructions"]
                self_reflection = self.mistral_ai_config["self_reflection"]
                model = self.mistral_ai_config["model"]
                mistral_ft = MistralAIChat(
                    model=model, temperature=temperature, max_tokens=max_tokens
                )
                self.mistral_ft_response = mistral_ft.send_message(
                    self.session_chat_history, prompt, instructions, self_reflection
                )
                self.mistral_ai_result = self.mistral_ft_response
                if call_receive:
                    await self.receive(self.mistral_ft_response)
                else:
                    return self.mistral_response
            
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_fineTunedMistralAI(self, call_receive=True):
        
        try:
            
            if "mysql" in self.steps and self.sql_result.lstrip().startswith('<img src="data:image'):
                if call_receive:
                    await self.receive(self.sql_result)
                else:
                    return self.sql_result
            else:
                
                prompt = self.process_prompt(self.mistral_ai_ft_config["prompt"])
                temperature = self.mistral_ai_ft_config["temperature"]
                max_tokens = self.mistral_ai_ft_config["max_tokens"]
                instructions = self.mistral_ai_ft_config["instructions"]
                self_reflection = self.mistral_ai_ft_config["self_reflection"]
                model = self.mistral_ai_ft_config["model"]
                mistral = FineTunedMistralAIChat(
                    model, temperature=temperature, max_tokens=max_tokens
                )
                self.mistral_response = mistral.send_message(
                    self.session_chat_history, prompt, instructions, self_reflection
                )
                self.mistral_ai_ft_result = self.mistral_response
                if call_receive:
                    await self.receive(self.mistral_ai_ft_result)
                else:
                    return self.mistral_response
            
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    def process_prompt(self, prompt_template):
        
        if not prompt_template:
            return self.input_data

        prompt = prompt_template
        placeholders = {
            "{url}": self.url_result,
            "{input}": self.input_data,
            "{document}": self.document_result,
            "{mysql-db}": self.sql_result,
            "{openai-llm}": self.open_ai_result,
            "{mistralai-llm}": self.mistral_ai_result,
            "{mistral-ft-llm}": self.mistral_ai_ft_result,
            "{google-search}": self.google_result,

        }
        for placeholder, value in placeholders.items():
            if placeholder in prompt:
                prompt = prompt.replace(placeholder, value)
                
        return prompt

    # Process final output
    async def process_output(self, call_receive=True):
        
        try:
            self.session_chat_history.append({"role": "user", "content": self.input_data})
            self.session_chat_history.append({"role": "assistant", "content": self.output})
            self.current_step = -1
                        
            if self.from_api:
                response_output = self.output
            elif contains_html_tags(self.output):
                response_output = self.output
            else:
                response_output = markdown.markdown(self.output, output_format='html5')#self.output.replace("\n","<br>") if isinstance(self.output,str) else ""

            response = {"message": response_output}

            # increment the chatbot run
            self.chatbot.no_of_runs += 1
            self.chatbot.save()
            

            await self.send(text_data=json.dumps(response))
        
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_zendesk(self, call_receive=True):
        
        try:
            prompt = self.process_prompt(self.zendesk_config["prompt"])
            zendesk_subdomain = self.zendesk_config["subdomain"]
            zendesk_auth_token = self.zendesk_config["auth_token"]

            zendesk = TicketHandler(
                zendesk_subdomain,
                zendesk_auth_token,
                self.message_history,
                prompt,
                self.llm,
            )
            self.zendesk_response = zendesk.generate_ticket(self.input_data)
            self.zendesk_result = self.zendesk_response
            self.message_history.add_user_message(self.input_data)
            self.message_history.add_ai_message(self.zendesk_response["output"])
            if call_receive:
                await self.receive(self.zendesk_response["output"])
            else:
                return self.zendesk_response

        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))

    async def process_serp_api(self,call_receive=True):
        try:
            no_of_results = self.serp_api_config["no_of_results"]
            query = self.input_data  
            self.google_result = perform_google_search(query,no_of_results)
            if call_receive:
                await self.receive(self.google_result)
            else:
                return self.google_result
        except Exception as ex:
            response = {
                "message": f'<span class="font-bold text-danger">Error : {ex}</span>'
            }
            await self.send(text_data=json.dumps(response))


