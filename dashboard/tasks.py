"""
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stealth_ai.settings')
django.setup()
"""

##########################

import os
from celery import shared_task
import uuid
import re
import docx 
from qdrant_client.models import PointStruct
from qdrant_client import QdrantClient
from dashboard.models import knowledgeBaseDoc, ScrappedUrls, ChatBotModel, FinetuneModel
import requests
from stealth_ai.settings import OPENAI_API_KEY,MISTRAL_API_KEY, DOCKER
from dashboard.utils import (
    create_qdrant_collection,
    extract_openai_data_from_csv_for_fine_tune,
    split_openai_jsonl_file,
    check_openai_finetune_status,
    extract_mistral_data_from_csv_for_fine_tune,
    train_and_deploy_mistral_model,
    get_model_name_and_config,
    check_mistral_finetune_status
)

# Code for url scrapping
@shared_task
def async_process_url(chatbot_id, url):

    chatbotObj = ChatBotModel.objects.get(pk=chatbot_id)
    collection_name = f"chatbot_{chatbotObj.uuid}_url_collection"
    create_qdrant_collection(collection_name)

    try:
        # Extract text from the file
        vectors_with_payload, extracted_text = extract_vectors_from_url(url)

        ScrappedUrls.objects.create(url=url,url_of=chatbotObj,extracted_text=extracted_text,collection_name=collection_name)

        if vectors_with_payload:
            # Prepare and upsert vectors with payloads into Qdrant collection
            url = "http://qdrant:6333" if DOCKER else "http://localhost:6333"
            client = QdrantClient(url=url)
            client.upsert(
                collection_name=collection_name,
                points=[
                    PointStruct(
                        id=vector_data[0],  # ID from the extracted vector data
                        vector=vector_data[1],  # Vector data
                        payload=vector_data[2]  # Payload data
                    )
                    for vector_data in vectors_with_payload
                ]
            )
    except Exception as e:
        # Handle any exceptions
        print(f"Error processing url: {e}")
        
def extract_text_from_url(url):
    try:
        # Make an HTTP GET request to the URL
        response = requests.get(url)
        if response.status_code == 200:
            from bs4 import BeautifulSoup

            # Parse the HTML content using BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            # Extract all paragraph texts
            paragraphs = soup.find_all('p')
            paragraph_texts = []
            for paragraph in paragraphs:
                text = paragraph.text.strip()
                if text:  # Check if the text is not empty
                    paragraph_texts.append(text)
            # Concatenate all paragraph texts into a single string
            scraped_data = ' '.join(paragraph_texts)
            return scraped_data
        else:
            print(f"Failed to fetch data from {url}. Status code: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from {url}: {e}")
        return None

def extract_vectors_from_url(url):
    vectors = []
    extracted_text = extract_text_from_url(url)
    if extracted_text is None:
        print("Failed to extract text from URL")
        return None,None
    else:
        chunk_size = 2048
        chunks = [extracted_text[i:i + chunk_size] for i in range(0, len(extracted_text), chunk_size)]
        for chunk in chunks:
            id = uuid.uuid4().hex
            cleaned_text = clean_text(chunk)
            response = async_get_text_embedding(cleaned_text)
            payload = {"text": cleaned_text}  # Additional payload
            vectors.append((id, response, payload))

    return vectors, extracted_text

"""_summary_

Code for document processing
"""

@shared_task
def async_process_file(file_upload_id,collection_name):
    
    try:
        # Retrieve the knowledgeBaseDoc instance
        file_upload = knowledgeBaseDoc.objects.get(id=file_upload_id)
        file_path = file_upload.file.path
        
        # Check if the file exists
        if not os.path.exists(file_path):
            print(f"File {file_path} does not exist.")
            return False

        # Extract text from the file
        vectors_with_payload = extract_vectors_from_file(file_path)
        
        if vectors_with_payload:
            # Prepare and upsert vectors with payloads into Qdrant collection
            url = "http://qdrant:6333" if DOCKER else "http://localhost:6333"
            client = QdrantClient(url=url)
            client.upsert(
                collection_name=collection_name,
                points=[
                    PointStruct(
                        id=vector_data[0],             # ID from the extracted vector data
                        vector=vector_data[1],         # Vector data
                        payload=vector_data[2]         # Payload data
                    )
                    for vector_data in vectors_with_payload
                ]
            )

    except Exception as e:
        # Handle any exceptions
        print(f"Error processing file: {e}")

def async_get_text_embedding(chunk):
    from mistralai.client import MistralClient

    # Get embeddings for a single chunk
    input_text = str(chunk)
    client = MistralClient(api_key=MISTRAL_API_KEY)
    embeddings_batch_response = client.embeddings(model="mistral-embed", input=input_text)
    return embeddings_batch_response.data[0].embedding

def clean_text(text):
    # Remove extra spaces and newlines
    cleaned_text = re.sub(r'\s+', ' ', text)
    # Remove special characters and numbers
    cleaned_text = re.sub(r'[^a-zA-Z\s]', '', cleaned_text)
    return cleaned_text.strip()

def extract_vectors_from_file(file_path):
    file_extension = os.path.splitext(file_path)[1].lower()
    vectors = []
    
    if file_extension == '.pdf':
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        from langchain_community.document_loaders import PyPDFLoader

        loader = PyPDFLoader(file_path, extract_images=False)
        data = loader.load()
        
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=2000,
            chunk_overlap=20,
            length_function=len,
            add_start_index=True,
        )

        texts = text_splitter.split_documents(data)

        for text in texts:
            id = uuid.uuid4().hex
            cleaned_text = clean_text(text.page_content)
            response = async_get_text_embedding(cleaned_text)
            payload = {"page": text.metadata['page'], "text": cleaned_text}  # Additional payload
            vectors.append((id, response, payload))

    elif file_extension == '.docx':
        try:
            doc = docx.Document(file_path)  # Use the docx module to read .docx files
        except Exception as e:
            print(f"Error reading .docx file: {e}") 
            return vectors
        
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        
        text = ' '.join(full_text)
        chunk_size = 2048
        chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]
        
        for chunk in chunks:
            id = uuid.uuid4().hex
            cleaned_text = clean_text(chunk)
            response = async_get_text_embedding(cleaned_text)
            payload = {"text": cleaned_text}  # Additional payload
            vectors.append((id, response, payload))

    elif file_extension == '.doc':
        import textract 

        try:
            text = textract.process(file_path).decode('utf-8')
        except Exception as e:
            print(f"Error reading .doc file: {e}")  # Debug print
            return vectors
        
        chunk_size = 2048
        chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]
        
        for chunk in chunks:
            id = uuid.uuid4().hex
            cleaned_text = clean_text(chunk)
            response = async_get_text_embedding(cleaned_text)
            payload = {"text": cleaned_text}  # Additional payload
            vectors.append((id, response, payload))

    elif file_extension == '.txt':
        with open(file_path, 'r') as file:
            text = file.read()
        chunk_size = 2048
        chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]
        
        for chunk in chunks:
            id = uuid.uuid4().hex
            cleaned_text = clean_text(chunk)
            response = async_get_text_embedding(cleaned_text)
            payload = {"text": cleaned_text}  # Additional payload
            vectors.append((id, response, payload))

    else:
        print(f"Unsupported file type: {file_extension}") 

    return vectors

"""_summary_

Code for finetuning LLM
"""

@shared_task
def async_check_finetune_status(finetune_model_id): 
    try:
        finetuneModelObj = FinetuneModel.objects.get(pk=finetune_model_id)
        provider = finetuneModelObj.provider
    except FinetuneModel.DoesNotExist:
        print(f'Fine tune model with id {finetune_model_id} doesnt exist')
    else:
        
        if provider == 'openai':        
            status = check_openai_finetune_status(finetuneModelObj=finetuneModelObj,OPENAI_API_KEY=OPENAI_API_KEY)

            if not status in ['succeeded','failed']:
                async_check_finetune_status.apply_async(args=[finetune_model_id],countdown=300)
                
        if provider == 'mistral':
            status = check_mistral_finetune_status(finetuneModelObj=finetuneModelObj)
            
            if not status in ['Completed','Failed']:
                async_check_finetune_status.apply_async(args=[finetune_model_id],countdown=300)
            

@shared_task
def async_start_finetuning(finetune_model_id):

        try:
            finetuneObj = FinetuneModel.objects.get(id=finetune_model_id)
            provider = finetuneObj.provider
        except FinetuneModel.DoesNotExist:
            print(f"finetune model with id {id} doesn't exist")
            return False
        else:
            # check if its a openai model or mistral and create condition
            if provider == "openai":
                if not extract_openai_data_from_csv_for_fine_tune(finetuneObj):
                    return False
                
                # split the pdf into train and test data set and save them in model
                if not split_openai_jsonl_file(finetuneObj):
                    return False
                
                from openai import OpenAI
                openaiClient = OpenAI(api_key=OPENAI_API_KEY)
                
                if not create_finetune_files(openaiClient=openaiClient,finetuneObj=finetuneObj):
                    return False

                if not create_fine_tuning_job(openaiClient=openaiClient,finetuneObj=finetuneObj):
                    finetuneObj.status = 'failed'
                    finetuneObj.save()
                    return False
                
                async_check_finetune_status.apply_async(args=[finetune_model_id],countdown=300)
        
            elif provider == "mistral":
                if not extract_mistral_data_from_csv_for_fine_tune(finetuneObj):  # working
                    return False

                # Validate the JSONL file
                model_endpoint, mistral_training_job_id = train_and_deploy_mistral_model(
                    model_id=finetuneObj.base_model_api_name,
                    local_data_file=finetuneObj.openai_training_file,
                    uuid=finetuneObj.uuid
                )

                if model_endpoint and mistral_training_job_id:
                    
                    finetuneObj.finetuned_model_api_name = model_endpoint
                    finetuneObj.mistral_training_job_id = mistral_training_job_id
                    finetuneObj.save()

                    finetuned_model_end_point_name, endpoint_config_name = get_model_name_and_config(
                        endpoint_name=model_endpoint
                    )

                    # Update finetuneObj attributes
                    finetuneObj.mistral_model_name = finetuned_model_end_point_name
                    finetuneObj.mistral_endpoint_config_name = endpoint_config_name

                    # Save the object once after all updates
                    finetuneObj.save()
                    
                    async_check_finetune_status.apply_async(args=[finetune_model_id],countdown=300)

            else:
                return False
            
            return True

def create_finetune_files(openaiClient,finetuneObj) -> bool:

    if not (finetuneObj.openai_training_file and finetuneObj.openai_validation_file):
        return False
    
    try:
        openai_training_file = openaiClient.files.create(
            file=open(finetuneObj.openai_training_file, "rb"),
            purpose="fine-tune"
        )

        openai_validation_file = openaiClient.files.create(
            file=open(finetuneObj.openai_validation_file, "rb"),
            purpose="fine-tune"
        )

        finetuneObj.openai_training_file_id = openai_training_file.id if openai_training_file.id else None
        finetuneObj.openai_validation_file_id = openai_validation_file.id if openai_validation_file.id else None
        finetuneObj.save()

    except Exception as e:
        print(f"An error occurred: {e}")
        return False
    else:
        return True
        
def create_fine_tuning_job(openaiClient, finetuneObj) -> bool:
    # Create training and validation files
    train_file_id, valid_file_id = finetuneObj.openai_training_file_id,finetuneObj.openai_validation_file_id

    if train_file_id is None or valid_file_id is None:
        print("Error: Failed to create training or validation file.")
        return False
        
    try:
        # Create the fine-tuning job
        response = openaiClient.fine_tuning.jobs.create(
            training_file=train_file_id,
            validation_file=valid_file_id,
            model=finetuneObj.base_model_api_name,
        )

        finetuneObj.openai_finetune_job_id = response.id
        finetuneObj.status = response.status

        if response.created_at and isinstance(response.created_at,int):
            finetuneObj.created_at = response.created_at
            
        finetuneObj.save()

    except Exception as e:
        print(f"An error occurred while creating the fine-tuning job: {e}")
        return False
    else:
        return True
    
@shared_task
def async_delete_finetuned_model(db_finetuned_model_id=None):
    try:
        from openai import OpenAI
        openaiClient = OpenAI(api_key=OPENAI_API_KEY)
        finetuned_model_api_name = None

        try:
            finetuneModelObj = FinetuneModel.objects.get(id=db_finetuned_model_id)
        except FinetuneModel.DoesNotExist:
            print(f'Finetuned chatbot doesnt exist : {db_finetuned_model_id}')
        else:
            finetuned_model_api_name = finetuneModelObj.finetuned_model_api_name
            provider = finetuneModelObj.provider
        
        if finetuned_model_api_name:

            if provider == 'openai':
                openaiClient.models.delete(finetuned_model_api_name)

                # delete related files on openai as well
                if finetuneModelObj.openai_training_file_id:
                    openaiClient.files.delete(file_id=finetuneModelObj.openai_training_file_id)
                
                if finetuneModelObj.openai_validation_file_id:
                    openaiClient.files.delete(file_id=finetuneModelObj.openai_validation_file_id)

                openai_result_files = finetuneModelObj.openai_result_files
                if openai_result_files:
                    result_files_list = openai_result_files.split(',')
                    for file in result_files_list:
                        openaiClient.files.delete(file_id=file)

                finetuneModelObj.delete()
                return True
            
            if provider == 'mistral':
                from dashboard.utils import delete_mistral_finetuned_model

                if delete_mistral_finetuned_model(
                    endpoint_name = finetuneModelObj.finetuned_model_api_name,
                    endpoint_config = finetuneModelObj.mistral_endpoint_config_name,
                    model_name = finetuneModelObj.mistral_model_name,
                    uuid_foldername=str(finetuneModelObj.uuid)
                ):
                    finetuneModelObj.delete()
        
    except Exception as ex:
        return str(ex)