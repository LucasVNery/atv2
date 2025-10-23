import boto3
import json
import time
import os
import sys
import hashlib
import requests
from datetime import datetime

endpoint_url = 'http://localhost:4567'
region_name = 'us-east-1'
aws_access_key_id = 'test'
aws_secret_access_key = 'test'

s3 = boto3.client('s3', 
                 endpoint_url=endpoint_url,
                 region_name=region_name,
                 aws_access_key_id=aws_access_key_id,
                 aws_secret_access_key=aws_secret_access_key)

dynamodb = boto3.resource('dynamodb', 
                         endpoint_url=endpoint_url,
                         region_name=region_name,
                         aws_access_key_id=aws_access_key_id,
                         aws_secret_access_key=aws_secret_access_key).Table('files')

def create_test_file(filename, content):
    with open(filename, 'w') as f:
        f.write(content)
    return filename

def upload_file_to_s3(filename, bucket):
    print(f"Fazendo upload do arquivo {filename} para o bucket {bucket}...")
    s3.upload_file(filename, bucket, filename)
    print(f"Upload concluído!")

def check_dynamodb_item(filename):
    print(f"Verificando item no DynamoDB para o arquivo {filename}...")
    
    time.sleep(5)
    
    response = dynamodb.get_item(Key={'pk': f'file#{filename}'})
    
    if 'Item' in response:
        item = response['Item']
        print(f"Item encontrado no DynamoDB:")
        print(f"  ID: {item['pk']}")
        print(f"  Status: {item['status']}")
        print(f"  Tamanho: {item['size']} bytes")
        print(f"  Checksum: {item['checksum']}")
        if 'processedAt' in item:
            print(f"  Processado em: {item['processedAt']}")
        return True
    else:
        print(f"Item não encontrado no DynamoDB para o arquivo {filename}")
        return False

def check_processed_bucket(filename):
    print(f"Verificando se o arquivo {filename} foi movido para o bucket processado...")
    
    try:
        s3.head_object(Bucket='ingestor-processed', Key=filename)
        print(f"Arquivo encontrado no bucket processado!")
        return True
    except Exception as e:
        print(f"Arquivo não encontrado no bucket processado: {str(e)}")
        return False

def test_api():
    print("Testando a API...")
    
    apis = boto3.client('apigateway', endpoint_url=endpoint_url).get_rest_apis()
    api_id = apis['items'][0]['id']
    
    api_url = f"http://localhost:4566/restapis/{api_id}/prod/_user_request_"
    
    print("Testando endpoint GET /files...")
    response = requests.get(f"{api_url}/files")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Resposta da API (GET /files):")
        print(f"  Status: {response.status_code}")
        print(f"  Quantidade de itens: {data.get('count', 0)}")
        
        if data.get('count', 0) > 0:
            item_id = data['items'][0]['pk']
            print(f"\nTestando endpoint GET /files/{item_id}...")
            response = requests.get(f"{api_url}/files/{item_id}")
            
            if response.status_code == 200:
                item = response.json()
                print(f"Resposta da API (GET /files/{item_id}):")
                print(f"  Status: {response.status_code}")
                print(f"  ID: {item.get('pk')}")
                print(f"  Status: {item.get('status')}")
                print(f"  Processado em: {item.get('processedAt', 'N/A')}")
            else:
                print(f"Erro ao consultar item: {response.status_code}")
                print(response.text)
    else:
        print(f"Erro ao listar itens: {response.status_code}")
        print(response.text)

def main():
    print("Iniciando teste do fluxo completo...")
    
    filename = "test_file.txt"
    content = "Este é um arquivo de teste para o File Ingestor."
    create_test_file(filename, content)
    
    upload_file_to_s3(filename, 'ingestor-raw')
    
    if check_dynamodb_item(filename):
        check_processed_bucket(filename)
        
        test_api()
    
    os.remove(filename)
    
    print("\nTeste concluído!")

if __name__ == "__main__":
    main()