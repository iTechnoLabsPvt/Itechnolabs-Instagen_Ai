from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from langchain.agents.agent_types import AgentType
from langchain_openai import ChatOpenAI
from stealth_ai.settings import OPENAI_API_KEY


class SQLAgentExecutor:
    def __init__(self, db_uri, model):
        self.db = SQLDatabase.from_uri(db_uri)
        self.llm = ChatOpenAI(model=model, temperature=0, openai_api_key=OPENAI_API_KEY)
        self.agent_executor = create_sql_agent(
            llm=self.llm,
            toolkit=SQLDatabaseToolkit(db=self.db, llm=self.llm),
            verbose=False,
            agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            handle_parsing_errors=True,
        )

    def execute_query(self, input_question):
        question = (
            "You are a data analyst and your job is to assist users with their queries regarding their data which is saved in MYSQL database. \n"
            f"{input_question} : This is user input query. "
            "You have to generate the SQL and get the data from database, If there is not data, just pass <b>No Data Available</b>` as output"
            "After getting the data from SQL, you have to format it so we can present it to user directly. "
            "Make sure to hide senstive database informations like id , if there is a phone number first its internal digits with *. "
            "Make sure to convert the rows into html tables, ."
            "The output from this will goes directly to a user, so the response should be professional and the customer is non technical, don't include anything that will confuse him. "
            "Always response in concise manner, don't ask for if you need any other assistance or if the response correct. "
            "and make sure the final data you produce will be totally in html div tag, no need to generate whole html document and the response you produce will directly go to user screen for rendering. "
            "Make sure not to include any markdown tags. Don't write anything unnecessary. be professional."
        )
        response = self.agent_executor.invoke(question)
        return response.get("output", "No Results found")
