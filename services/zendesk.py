import requests
from langchain.agents import  AgentExecutor
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate,MessagesPlaceholder
from langchain_core.tools import tool
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory

@tool
def create_ticket( subject: str, description: str):
    """
    Create a ticket in Zendesk with the given subject and description.
    
    Args:
        subject (str): The subject of the ticket.
        description (str): The description of the ticket.
    
    Returns:
        dict: The JSON response from the Zendesk API.
    """
    url = f"https://{global_subdomain}.zendesk.com/api/v2/tickets"
    
    headers = {
        "Authorization": f"Basic {global_auth_token}",
        "Content-Type": "application/json"
    }
    data = {
        "ticket": {
            "subject": subject,
            "description": description
        }
    }
    response = requests.post(url, headers=headers, json=data)
    return response.json()

@tool
def show_ticket(ticket_id: str):
    """
    Show details of a ticket in Zendesk by ticket ID.
    
    Args:
        ticket_id (str): The ID of the ticket to show.
    
    Returns:
        dict: The JSON response from the Zendesk API containing ticket details.
    """
    url = f"https://{global_subdomain}.zendesk.com/api/v2/tickets/{ticket_id}"
    
    headers = {
        "Authorization": f"Basic {global_auth_token}",
        "Content-Type": "application/json"
    }
    response = requests.get(url, headers=headers)
    return response.json()


class TicketHandler:
    def __init__(self, zendesk_subdomain, zendesk_auth_token,message_history,prompt,llm):
        
       
        global global_subdomain
        global global_auth_token
        global_subdomain =  zendesk_subdomain
        global_auth_token = zendesk_auth_token
        self.llm = llm
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", prompt),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])
        self.message_history = message_history
        
        self.tools = [create_ticket,show_ticket]
        self.store = {}


    def get_session_history(self,session_id: str) -> BaseChatMessageHistory:
        if session_id not in self.store:
            self.store[session_id] = self.message_history
        return self.store[session_id]
    
    def generate_ticket(self, msg):
        agent = create_tool_calling_agent(self.llm, self.tools, self.prompt)
        agent_executor = AgentExecutor(agent=agent, tools=self.tools, verbose=True)
        agent_with_chat_history = RunnableWithMessageHistory(
        agent_executor,
        self.get_session_history,
       
        input_messages_key="input",
        history_messages_key="history",
    )
        response = agent_with_chat_history.invoke(
            {"input": msg,"history":self.message_history},
            config={"configurable": {"session_id": 1}},
        )
        
        return response
