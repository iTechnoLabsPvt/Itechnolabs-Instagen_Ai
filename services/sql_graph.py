
import os
import re
import base64
import pandas as pd
from langchain_community.utilities import SQLDatabase
from langchain.agents.agent_types import AgentType
from langchain_openai import ChatOpenAI
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
from langchain_experimental.agents.agent_toolkits.pandas.prompt import PREFIX_FUNCTIONS
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain_community.agent_toolkits.sql.toolkit import SQLDatabaseToolkit
from stealth_ai.settings import OPENAI_API_KEY

def extract_sql_query(input_string):
    # Define a regex pattern to match SQL queries
    pattern = r"(SELECT.*?;)"
    
    # Use re.search to extract the first SQL query
    match = re.search(pattern, input_string, re.IGNORECASE | re.DOTALL)
    
    # Return the matched query or None if no match is found
    return match.group(0) if match else None

class SQLAgentGraphExecutor:
    def __init__(self, db_uri, model):
        self.db = SQLDatabase.from_uri(db_uri)
        self.db_uri = db_uri
        self.llm = ChatOpenAI(model=model, temperature=0, openai_api_key=OPENAI_API_KEY)
        self.agent_executor = create_sql_agent(
            llm=self.llm,
            toolkit=SQLDatabaseToolkit(db=self.db, llm=self.llm),
            verbose=False,
            agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
            handle_parsing_errors=True
        )

    def execute_query(self, input_question):
        print("executor start")
        try:
            
            query = input_question + ". `Make sure to just return the SQL query as it will directly feed to sql executor, remove any markdown or other tags. Make sure to add semicolom at end of SQL query`"
            print(query)
            response =  self.agent_executor.invoke(query)
            result = response.get('output',"")

            sql_query = extract_sql_query(result)
            
            print(response,sql_query,'<<<<<<<<<<<<<<<<<<<<<<<<<<<<')

            # Process the SQL result
            df = pd.read_sql(sql_query,self.db_uri)
                      
            prefix = (
                f"{PREFIX_FUNCTIONS} the data is already available in df variable. We need to generate chart from different types of chart like Donut Chart,Pie Chart,Line Chart, Area Chart,Stacked Bar Chart, Bar Chart, Bubble Scatter Plot, Funnel Chart, Treemap,Box Plot,Density Maps,Histogram etc. and Save chart image to plot.png"
            "Always Save chart image to plot.png and don't use .show()"
            )

            agent = create_pandas_dataframe_agent(
                ChatOpenAI(temperature=0,openai_api_key=OPENAI_API_KEY),
                df,
                verbose=False,
                agent_type=AgentType.OPENAI_FUNCTIONS,
                prefix=prefix,
                handle_parsing_errors=True
            )

            output = agent.invoke(f"Using python `Seaborn` library, Visualize the data using an appropriate chart type based on the input question '{input_question}' and the provided dataframe, and save the resulting chart as 'plot.png'. If you are not able to general graph using `Seaborn` use `Matplotlib`")
           
            plot_filename = 'plot.png'

            if os.path.exists(plot_filename):
                # Read the plot image and encode it to base64
                with open(plot_filename, "rb") as img_file:
                    encoded_image = base64.b64encode(img_file.read()).decode("utf-8")

                # Construct the HTML code to display the image
                html_code = f'<img src="data:image/png;base64,{encoded_image}" alt="Plot Image" width="75%" height="75%">'
                os.remove(plot_filename)
            else:
                html_code = output['output']


            return html_code
        except Exception as e:
            return f"An error occurred: {str(e)}"


