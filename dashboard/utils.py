from stealth_ai.settings import (
    AWS_ACCESS_KEY,
    AWS_REGION_NAME,
    AWS_SECRET_KEY,
    DOCKER
)

def test_db_connection(db_name: str, username: str, password: str, host: str = "localhost", port: int | str = 3306) -> bool:
    from sqlalchemy import create_engine, inspect
    from sqlalchemy.exc import OperationalError

    try:
        db_url = f"mysql://{username}:{password}@{host}:{port}/{db_name}"
        with create_engine(db_url).connect() as connection:
            inspector = inspect(connection)
            table_names = inspector.get_table_names()
            return True
        
    except OperationalError as e:
        print(f"The error '{e}' occurred")
        return False
    
def delete_qdrant_collection(collection_name: str) -> bool:
    from qdrant_client import QdrantClient

    url = "http://qdrant:6333" if DOCKER else "http://localhost:6333"
    qdrant_client = QdrantClient(url=url)

    try:
        qdrant_client.delete_collection(collection_name=collection_name)
        print(f"Qdrant collection '{collection_name}' deleted successfully.")
        return True

    except Exception as ex:
        print(f"Failed to delete Qdrant collection: {ex}")
        return False

def create_qdrant_collection(collection_name:str) -> bool:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams

    url = "http://qdrant:6333" if DOCKER else "http://localhost:6333"
    qdrant_client = QdrantClient(url=url)
        
    try:
        # first delete the old collection if any exists
        delete_qdrant_collection(collection_name=collection_name)

        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=1024, distance=Distance.DOT),
        )
        print(f"Qdrant collection '{collection_name}' created successfully.")
        return True
    
    except Exception as e:
        print(f"Failed to create Qdrant collection: {e}")
        return False
    
"""_summary_

Fine tune OpenAi LLMs utils
"""

def validate_openai_csv_file(input_file) -> bool:
    import re
    from pandas import read_csv as ReadCsv,read_excel as ReadExcel, isna as IsNa
    from io import BytesIO

    def clean_text(text):
        # Replace or remove special characters from the text
        cleaned_text = re.sub(r'’', '', text)
        return cleaned_text

    # Read the csv file
    try:
        file = input_file.read()
                
        if input_file.name.endswith('.csv'):
            df = ReadCsv(BytesIO(file))
        
        elif input_file.name.endswith('.xlsx'):
            df = ReadExcel(BytesIO(file))
        
        else:
            return False

        # Initialize a list to store the JSON objects
        json_objects = []
        for index, row in df.iterrows():

            # Clean the text for each column
            system_content = clean_text(row['System']) if not IsNa(row['System']) else None
            user_content = clean_text(row['User Content']) if not IsNa(row['User Content']) else None
            assistant_content = clean_text(row['Assistant Content']) if not IsNa(row['Assistant Content']) else None
            user2_content = clean_text(row['User2']) if not IsNa(row['User2']) else None
            assistant_content1 = clean_text(row['Assistant Content1']) if not IsNa(row['Assistant Content1']) else None

            # Check if system_content, user_content, or assistant_content is missing
            if system_content is None or user_content is None or assistant_content is None:
                print('Error: Missing required content')
                return False

            # Adjust the weight of assistant_content if user2_content or assistant_content1 is missing
            if user2_content is None or assistant_content1 is None:
                weight = 1
            else:
                weight = 0

            # Create the JSON structure for each row
            json_object = {
                "messages": [
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": user_content},
                    {"role": "assistant", "content": assistant_content, "weight": weight},
                ]
            }

            # Only add user2 and assistant_content1 messages if they are present
            if user2_content is not None and assistant_content1 is not None:
                json_object["messages"].extend([
                    {"role": "user", "content": user2_content},
                    {"role": "assistant", "content": assistant_content1, "weight": 1}
                ])

            # Append the JSON object to the list
            json_objects.append(json_object)

    except Exception as ex:
        print(f'Exception in reading CSV : {ex}')
        return False
    else:
        return True

def extract_openai_data_from_csv_for_fine_tune(finetuneObj) -> bool:
    import re,json
    from pandas import read_csv as ReadCsv,read_excel as ReadExcel, isna as IsNa
    from pathlib import Path

    file_path = Path(finetuneObj.csv_file.path)
    directory_path = file_path.parent
    
    output_jsonl_file = directory_path / "extracted_data.jsonl"

    def clean_text(text):
        # Replace or remove special characters from the text
        cleaned_text = re.sub(r'’', '', text)
        return cleaned_text

    # Read the csv file
    try:
        file = finetuneObj.csv_file
        
        if file.name.endswith('.csv'):
            df = ReadCsv(file.path)
        
        elif file.name.endswith('.xlsx'):
            df = ReadExcel(file.path)
        
        else:
            return False

        # Initialize a list to store the JSON objects
        json_objects = []
        for index, row in df.iterrows():

            # Clean the text for each column
            system_content = clean_text(row['System']) if not IsNa(row['System']) else None
            user_content = clean_text(row['User Content']) if not IsNa(row['User Content']) else None
            assistant_content = clean_text(row['Assistant Content']) if not IsNa(row['Assistant Content']) else None
            user2_content = clean_text(row['User2']) if not IsNa(row['User2']) else None
            assistant_content1 = clean_text(row['Assistant Content1']) if not IsNa(row['Assistant Content1']) else None

            # Check if system_content, user_content, or assistant_content is missing
            if system_content is None or user_content is None or assistant_content is None:
                print(f'Error: Missing required content')
                return False

            # Adjust the weight of assistant_content if user2_content or assistant_content1 is missing
            if user2_content is None or assistant_content1 is None:
                weight = 1
            else:
                weight = 0

            # Create the JSON structure for each row
            json_object = {
                "messages": [
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": user_content},
                    {"role": "assistant", "content": assistant_content, "weight": weight},
                ]
            }

            # Only add user2 and assistant_content1 messages if they are present
            if user2_content is not None and assistant_content1 is not None:
                json_object["messages"].extend([
                    {"role": "user", "content": user2_content},
                    {"role": "assistant", "content": assistant_content1, "weight": 1}
                ])

            # Append the JSON object to the list
            json_objects.append(json_object)

        # Write the JSON objects to the output file in JSONL format
        if output_jsonl_file:
            with open(output_jsonl_file, 'w', encoding='utf-8') as f:
                for json_object in json_objects:
                    f.write(json.dumps(json_object) + '\n')

            finetuneObj.jsonl_file = output_jsonl_file
            finetuneObj.save()

    except Exception as ex:
        #delete output_jsonl_file on exception

        if output_jsonl_file.exists():
            output_jsonl_file.unlink()

        finetuneObj.jsonl_file = None
        finetuneObj.save()

        print(f'Exception in reading CSV : {ex}')
        return False
    else:
        return True


def split_openai_jsonl_file(finetuneObj, split_ratio=0.8):
    import random
    from pathlib import Path

    try:
        file_path = Path(finetuneObj.jsonl_file)
        directory_path = file_path.parent

        train_file = directory_path / "train_data.jsonl"
        valid_file = directory_path / "validate_data.jsonl"

        # Read the JSONL file and load its contents
        with open(file_path, 'r') as f:
            data = f.readlines()

        # Shuffle the data
        random.shuffle(data)

        # Split data into training and validation sets
        split_index = int(len(data) * split_ratio)
        train_data = data[:split_index]
        valid_data = data[split_index:]

        def write_messages(data, file):
            for line in data:
                # Remove leading/trailing whitespace and split into individual JSON objects
                messages = line.strip().split('}{')
                # Write each message to a new line in the file
                for message in messages:
                    # Add back the braces for valid JSON syntax
                    if message.endswith('}') and not message.startswith('{'):
                        message = '{' + message
                    if message.startswith('}') and not message.endswith('}'):
                        message = message + '}'
                    file.write(message + '\n')

        # Write training data to file
        with open(train_file, 'w',) as f_train:
            write_messages(train_data, f_train)

        # Write validation data to file
        with open(valid_file, 'w') as f_valid:
            write_messages(valid_data, f_valid)

        #save file paths in finetuneObj

        finetuneObj.openai_training_file = train_file
        finetuneObj.openai_validation_file = valid_file
        finetuneObj.save()

    except Exception as ex:
        print(f'split_openai_jsonl_file exception : {ex}')

        if train_file.exists():
            train_file.unlink()

        if valid_file.exists():
            valid_file.unlink()

        finetuneObj.openai_training_file = None
        finetuneObj.openai_validation_file = None
        finetuneObj.save()

        return False
    else:
        return True
    
def check_openai_finetune_status(finetuneModelObj,OPENAI_API_KEY):
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)

    job_id = finetuneModelObj.openai_finetune_job_id

    if job_id is None:
        return 'Invalid Job id'

    try:
        openaiStatus = client.fine_tuning.jobs.retrieve(job_id)

        if openaiStatus.status != 'succeeded' and openaiStatus.error.code:
            return openaiStatus.error.message
        
        if openaiStatus.status == 'succeeded':
            finetuneModelObj.finetuned_model_api_name = openaiStatus.fine_tuned_model
            finetuneModelObj.openai_result_files = ','.join(openaiStatus.result_files) if isinstance(openaiStatus.result_files,list) and len(openaiStatus.result_files) > 1 else None
            finetuneModelObj.deployed = True

        if openaiStatus.created_at and isinstance(openaiStatus.created_at, int):
            finetuneModelObj.created_at = openaiStatus.created_at

        if openaiStatus.finished_at and isinstance(openaiStatus.finished_at, int):
            finetuneModelObj.finished_at = openaiStatus.finished_at

        finetuneModelObj.status = openaiStatus.status
        # finetuneModelObj.finetune_job_eta = openaiStatus.estimated_finish
        finetuneModelObj.save()
        return str(openaiStatus.status)

    except Exception as ex:
        return f'Exception: {ex}'

def get_openai_finetune_events(finetuneModelObj,OPENAI_API_KEY):
    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)

    job_id = finetuneModelObj.openai_finetune_job_id

    if job_id is None:
        return 'Invalid Job id'

    try:
        openaiEvents = client.fine_tuning.jobs.list_events(fine_tuning_job_id=job_id)
        return_data = []

        for event in openaiEvents:
            data = {
                'id' : event.id,
                'created_at' : event.created_at,
                'message' : event.message,
                'level' : event.level,
                'object' : event.object
            }
            return_data.append(data)

        return return_data
    
    except Exception as ex:
        return f'Exception: {ex}'
    
"""_summary_

Fine tune Mistral LLMs utils
"""
aws_creds = {
    "aws_access_key_id": AWS_ACCESS_KEY,
    "aws_secret_access_key": AWS_SECRET_KEY,
    "region_name": AWS_REGION_NAME
}

def validate_mistral_csv_file(input_file) -> bool:
    import re
    from pandas import read_csv as ReadCsv,read_excel as ReadExcel
    from io import BytesIO

    required_columns = ['question', 'context', 'answer']

    # Read the csv file
    try:
        file = input_file.read()
        
        if input_file.name.endswith('.csv'):
            df = ReadCsv(BytesIO(file))
        elif input_file.name.endswith('.xlsx'):
            df = ReadExcel(BytesIO(file))
        else:
            return False

        # Check if all required columns are present in the DataFrame
        if not all(column in df.columns for column in required_columns):
            print(f"CSV file is missing required columns. Required columns: {required_columns}")
            print(f"Columns found: {list(df.columns)}")
            return False

        # Check if any rows are missing required values
        missing_values = df[required_columns].isnull().any(axis=1)
        if missing_values.any():
            print("Some rows are missing required columns:")
            print(df[missing_values])
            return False
            # Check for wildcard characters, Unicode characters, or non-ASCII codes in each column
        for column in df.columns:
            if any(re.search(r'[^\x00-\x7F]', str(value)) for value in df[column]):
                print(f"Column '{column}' contains wildcard characters, Unicode characters, or non-ASCII codes.")
                return False
        print("All rows contain the required columns.")
        return True

    except Exception as e:
        print(f"An error occurred: {e}")
        return False
    
def extract_mistral_data_from_csv_for_fine_tune(finetuneObj) -> bool:
    import re
    from pandas import read_csv as ReadCsv,read_excel as ReadExcel
    from pathlib import Path

    file_path = Path(finetuneObj.csv_file.path)
    directory_path = file_path.parent
    output_jsonl_file = directory_path / "extracted_data.jsonl"

    required_columns = ['question', 'context', 'answer']

    try:
        file = finetuneObj.csv_file
        
        if file.name.endswith('.csv'):
            df = ReadCsv(file.path)
        
        elif file.name.endswith('.xlsx'):
            df = ReadExcel(file.path)
        else:
            return False

        # Check if all required columns are present in the DataFrame
        if not all(column in df.columns for column in required_columns):
            print(f"CSV file is missing required columns. Required columns: {required_columns}")
            print(f"Columns found: {list(df.columns)}")
            return False

        # Check if any rows are missing required values
        missing_values = df[required_columns].isnull().any(axis=1)
        if missing_values.any():
            print("Some rows are missing required columns:")
            print(df[missing_values])
            return False
            # Check for wildcard characters, Unicode characters, or non-ASCII codes in each column
        for column in df.columns:
            if any(re.search(r'[^\x00-\x7F]', str(value)) for value in df[column]):
                print(f"Column '{column}' contains wildcard characters, Unicode characters, or non-ASCII codes.")
                return False
            
        df.to_json(output_jsonl_file, orient='records', lines=True)
        print("All rows contain the required columns.")

        finetuneObj.openai_training_file = output_jsonl_file
        finetuneObj.save()
        return True

    except Exception as e:

        finetuneObj.openai_training_file = None
        finetuneObj.save()
        print(f"An error occurred: {e}")
        return False

def train_and_deploy_mistral_model(model_id: str, local_data_file:str , uuid: str) -> tuple:
    import json
    from boto3 import Session as BotoSession
    from sagemaker.s3 import S3Uploader
    from sagemaker.jumpstart.estimator import JumpStartEstimator
    from sagemaker.session import Session as SageMakerSession
    from pathlib import Path

    try:
        # Initialize the SageMaker session with credentials
        boto_session = BotoSession(**aws_creds)
        sagemaker_session = SageMakerSession(boto_session=boto_session)

        # Get the directory of the current script
        script_dir = Path(__file__).parent.resolve()

        # Verify local file paths using pathlib
        template_file = script_dir / "template.json"
        local_data_file = Path(local_data_file).resolve()

        train_data_location = f"s3://mistralfinetunedata/training_dataset/{uuid}"
        S3Uploader.upload(local_path=local_data_file, desired_s3_uri=train_data_location, sagemaker_session=sagemaker_session)
        S3Uploader.upload(local_path=template_file, desired_s3_uri=train_data_location, sagemaker_session=sagemaker_session)
        print(f"Training data: {train_data_location}")

        # Define the JumpStartEstimator
        instruction_tuned_estimator = JumpStartEstimator(
            model_id=model_id,
            hyperparameters={"instruction_tuned": "True"},
            environment={"accept_eula": json.dumps(False)},
            instance_type="ml.g5.48xlarge",#"ml.g5.12xlarge",
            role="arn:aws:iam::058264511018:role/service-role/AmazonSageMaker-ExecutionRole-20240530T152667",
            sagemaker_session=sagemaker_session
        )

        # Start training
        instruction_tuned_estimator.fit({"train": train_data_location}, logs=True)

        # Get the name of the latest training job
        training_job_name = instruction_tuned_estimator.latest_training_job.job_name

        # Deploy the trained model as an endpoint
        instruction_tuned_predictor = instruction_tuned_estimator.deploy(instance_type="ml.g5.48xlarge")

        # Get endpoint name
        endpoint_name = instruction_tuned_predictor.endpoint_name

        return endpoint_name, training_job_name

    except Exception as e:
        print("An error occurred:", e)
        return None, None

def check_mistral_finetune_status(finetuneModelObj) -> str | None:
    from boto3 import Session as BotoSession
    from sagemaker.session import Session as SageMakerSession
    from datetime import datetime

    try:
        # Initialize the SageMaker session with credentials
        boto_session = BotoSession(**aws_creds)
        sagemaker_session = SageMakerSession(boto_session=boto_session)

        # Call the DescribeTrainingJob API using the sagemaker_session object
        training_job = sagemaker_session.describe_training_job(finetuneModelObj.mistral_training_job_id)

        # Extract the status from the response
        training_job_status = training_job['TrainingJobStatus']
        
        if isinstance(training_job_status,str) and training_job_status == 'Completed':
            finetuneModelObj.finished_at = datetime.now().timestamp()
            finetuneModelObj.deployed = True

        finetuneModelObj.status = training_job_status
        finetuneModelObj.save()
        return training_job_status

    except Exception as e:
        print("An error occurred:", e)
        return None
        
def get_model_name_and_config(endpoint_name: str) -> tuple:
    from botocore.exceptions import ClientError
    from boto3 import Session as BotoSession

    try:
        # Initialize a boto3 session with credentials
        boto3_session = BotoSession(**aws_creds)

        # Initialize a SageMaker client with the session
        sagemaker_client = boto3_session.client('sagemaker')

        # Get the endpoint configuration name
        response = sagemaker_client.describe_endpoint(EndpointName=endpoint_name)
        endpoint_config_name = response['EndpointConfigName']

        # Get the endpoint configuration details
        response = sagemaker_client.describe_endpoint_config(EndpointConfigName=endpoint_config_name)
        production_variants = response['ProductionVariants']

        # Assuming there's only one production variant
        model_name = production_variants[0]['ModelName']

        return model_name, endpoint_config_name
    
    except ClientError as e:
        print("An error occurred:", e)
        return None, None
        

def invoke_endpoint(endpoint_name: str, inputs: str) -> dict | None:
    from boto3 import Session as BotoSession
    import json

    try:
        # Initialize a boto3 session with credentials
        boto3_session = BotoSession(**aws_creds)

        # Initialize the SageMaker runtime client with the session
        sagemaker_runtime = boto3_session.client('sagemaker-runtime')

        # Prepare the input data
        payload = {
            "inputs": inputs,
            # "parameters": {
            #     "max_new_tokens": 2000
            # }
        }

        payload_json = json.dumps(payload)

        # Encode the JSON string into bytes
        payload_bytes = payload_json.encode('utf-8')

        # Send inference request to the endpoint
        response = sagemaker_runtime.invoke_endpoint(
            EndpointName=endpoint_name,
            Body=payload_bytes,
            ContentType='application/json'
        )

        # Parse the response
        result = json.loads(response['Body'].read())
        return result

    except Exception as e:
        print("An error occurred:", e)
        return None

def delete_mistral_finetuned_model(endpoint_name: str, model_name: str, endpoint_config: str, uuid_foldername: str) -> bool:
    from boto3 import Session as BotoSession
    from botocore.exceptions import ClientError

    try:

        # Initialize a boto3 session with credentials
        boto_session = BotoSession(**aws_creds)

        # Initialize the SageMaker session
        sagemaker_session = boto_session.client('sagemaker')

        # Initialize the S3 client
        s3 = boto_session.client('s3')

        # Delete the endpoint
        sagemaker_session.delete_endpoint(EndpointName=endpoint_name)
        print(f"Endpoint '{endpoint_name}' deleted successfully.")

        # Delete the model
        sagemaker_session.delete_model(ModelName=model_name)
        print(f"Model '{model_name}' deleted successfully.")

        # Delete the endpoint configuration
        sagemaker_session.delete_endpoint_config(EndpointConfigName=endpoint_config)
        print(f"Endpoint configuration '{endpoint_config}' deleted successfully.")

        folder_name = f'training_dataset/{uuid_foldername}'
        response = s3.list_objects_v2(Bucket='mistralfinetunedata', Prefix=folder_name)
        
        if 'Contents' in response:
            objects_to_delete = [{'Key': obj['Key']} for obj in response['Contents']]

            # Delete the objects
            s3.delete_objects(
                Bucket='mistralfinetunedata',
                Delete={'Objects': objects_to_delete}
            )
            print(f"Deleted {len(objects_to_delete)} objects from mistralfinetunedata/{folder_name}")

            # Delete the folder key if it exists
            s3.delete_object(Bucket='mistralfinetunedata', Key=folder_name)
            print(f"Folder '{folder_name}' deleted successfully.")
        else:
            print(f"No objects found in mistralfinetunedata/{folder_name}")

        return True
    except ClientError as e:
        print("An error occurred in delete_endpoint function : ", e)
        return False
    
"""_summary_
Zendesk function
"""
def check_zendesk_credentials(subdomain: str, email: str, api_token: str) -> bool:
    from requests.auth import HTTPBasicAuth
    from requests import get as RequestGet

    try:
        url = f"https://{subdomain}.zendesk.com/api/v2/users/me.json"
        auth = HTTPBasicAuth(f"{email}/token", api_token)

        response = RequestGet(url, auth=auth)

        if response.status_code == 200:
            user_info = response.json()
            if isinstance(user_info,dict) and 'user' in user_info and 'id' in user_info['user'] and user_info['user']['id'] not in [None,'']:
                return True
        
        return False
    
    except Exception as ex:
        return False

