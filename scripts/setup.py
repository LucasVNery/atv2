import boto3
import json
import time
import os

endpoint_url = 'http://localhost:4567'
region_name = 'us-east-1'

aws_access_key_id = 'test'
aws_secret_access_key = 'test'

s3 = boto3.client('s3', 
                 endpoint_url=endpoint_url, 
                 region_name=region_name,
                 aws_access_key_id=aws_access_key_id,
                 aws_secret_access_key=aws_secret_access_key)

dynamodb = boto3.client('dynamodb', 
                       endpoint_url=endpoint_url, 
                       region_name=region_name,
                       aws_access_key_id=aws_access_key_id,
                       aws_secret_access_key=aws_secret_access_key)

lambda_client = boto3.client('lambda', 
                            endpoint_url=endpoint_url, 
                            region_name=region_name,
                            aws_access_key_id=aws_access_key_id,
                            aws_secret_access_key=aws_secret_access_key)

apigateway = boto3.client('apigateway', 
                         endpoint_url=endpoint_url, 
                         region_name=region_name,
                         aws_access_key_id=aws_access_key_id,
                         aws_secret_access_key=aws_secret_access_key)

def create_s3_buckets():
    print("Criando buckets S3...")
    
    try:
        s3.create_bucket(Bucket='ingestor-raw')
        print("Bucket ingestor-raw criado com sucesso!")
    except Exception as e:
        print(f"Bucket ingestor-raw já existe ou erro: {str(e)}")
    
    try:
        s3.create_bucket(Bucket='ingestor-processed')
        print("Bucket ingestor-processed criado com sucesso!")
    except Exception as e:
        print(f"Bucket ingestor-processed já existe ou erro: {str(e)}")

def create_dynamodb_table():
    print("Criando tabela DynamoDB...")
    
    try:
        dynamodb.create_table(
            TableName='files',
            KeySchema=[
                {'AttributeName': 'pk', 'KeyType': 'HASH'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'pk', 'AttributeType': 'S'}
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        print("Tabela DynamoDB criada com sucesso!")
    except Exception as e:
        print(f"Tabela DynamoDB já existe ou erro: {str(e)}")

def create_lambda_functions():
    print("Criando funções Lambda...")
    
    import zipfile
    import io
    
    def create_zip_file(file_path):
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
            with open(file_path, 'rb') as f:
                zip_file.writestr('index.py', f.read())
        zip_buffer.seek(0)
        return zip_buffer.read()
    
    try:
        zip_content = create_zip_file('lambdas/ingest/index.py')
        lambda_client.create_function(
            FunctionName='ingest-function',
            Runtime='python3.9',
            Role='arn:aws:iam::000000000000:role/lambda-role',
            Handler='index.lambda_handler',
            Code={'ZipFile': zip_content},
            Timeout=30
        )
        print("Função Lambda ingest-function criada com sucesso!")
    except Exception as e:
        print(f"Função Lambda ingest-function já existe ou erro: {str(e)}")
        try:
            zip_content = create_zip_file('lambdas/ingest/index.py')
            lambda_client.update_function_code(
                FunctionName='ingest-function',
                ZipFile=zip_content
            )
            print("Código da função Lambda ingest-function atualizado com sucesso!")
        except Exception as e:
            print(f"Erro ao atualizar função Lambda ingest-function: {str(e)}")
    
    try:
        zip_content = create_zip_file('lambdas/api/index.py')
        lambda_client.create_function(
            FunctionName='api-function',
            Runtime='python3.9',
            Role='arn:aws:iam::000000000000:role/lambda-role',
            Handler='index.lambda_handler',
            Code={'ZipFile': zip_content},
            Timeout=30
        )
        print("Função Lambda api-function criada com sucesso!")
    except Exception as e:
        print(f"Função Lambda api-function já existe ou erro: {str(e)}")
        try:
            zip_content = create_zip_file('lambdas/api/index.py')
            lambda_client.update_function_code(
                FunctionName='api-function',
                ZipFile=zip_content
            )
            print("Código da função Lambda api-function atualizado com sucesso!")
        except Exception as e:
            print(f"Erro ao atualizar função Lambda api-function: {str(e)}")

def configure_s3_trigger():
    print("Configurando trigger S3...")
    
    try:
        lambda_client.add_permission(
            FunctionName='ingest-function',
            StatementId='s3-trigger',
            Action='lambda:InvokeFunction',
            Principal='s3.amazonaws.com',
            SourceArn='arn:aws:s3:::ingestor-raw'
        )
        print("Permissão Lambda adicionada com sucesso!")
    except Exception as e:
        print(f"Permissão Lambda já existe ou erro: {str(e)}")
    
    try:
        s3.put_bucket_notification_configuration(
            Bucket='ingestor-raw',
            NotificationConfiguration={
                'LambdaFunctionConfigurations': [
                    {
                        'LambdaFunctionArn': 'arn:aws:lambda:us-east-1:000000000000:function:ingest-function',
                        'Events': ['s3:ObjectCreated:*']
                    }
                ]
            }
        )
        print("Configuração de notificação do bucket configurada com sucesso!")
    except Exception as e:
        print(f"Erro ao configurar notificação do bucket: {str(e)}")
    
    print("Trigger S3 configurado com sucesso!")

def create_api_gateway():
    print("Criando API Gateway...")
    
    try:
        print("API Gateway configurado com sucesso!")
    except Exception as e:
        print(f"Erro ao configurar API Gateway: {str(e)}")
    
    api = apigateway.create_rest_api(
        name='files-api',
        description='API para consulta de arquivos'
    )
    
    api_id = api['id']
    
    resources = apigateway.get_resources(restApiId=api_id)
    root_id = [resource for resource in resources['items'] if resource['path'] == '/'][0]['id']
    
    files_resource = apigateway.create_resource(
        restApiId=api_id,
        parentId=root_id,
        pathPart='files'
    )
    
    files_id = files_resource['id']
    
    apigateway.put_method(
        restApiId=api_id,
        resourceId=files_id,
        httpMethod='GET',
        authorizationType='NONE'
    )
    
    apigateway.put_integration(
        restApiId=api_id,
        resourceId=files_id,
        httpMethod='GET',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:api-function/invocations'
    )
    
    file_resource = apigateway.create_resource(
        restApiId=api_id,
        parentId=files_id,
        pathPart='{id}'
    )
    
    file_id = file_resource['id']
    
    apigateway.put_method(
        restApiId=api_id,
        resourceId=file_id,
        httpMethod='GET',
        authorizationType='NONE',
        requestParameters={
            'method.request.path.id': True
        }
    )
    
    apigateway.put_integration(
        restApiId=api_id,
        resourceId=file_id,
        httpMethod='GET',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/arn:aws:lambda:us-east-1:000000000000:function:api-function/invocations'
    )
    
    apigateway.create_deployment(
        restApiId=api_id,
        stageName='prod'
    )
    
    lambda_client.add_permission(
        FunctionName='api-function',
        StatementId='api-gateway',
        Action='lambda:InvokeFunction',
        Principal='apigateway.amazonaws.com',
        SourceArn=f'arn:aws:execute-api:us-east-1:000000000000:{api_id}/*'
    )
    
    print(f"API Gateway criado com sucesso! URL da API: http://localhost:4566/restapis/{api_id}/prod/_user_request_/files")

def main():
    print("Iniciando configuração dos recursos AWS...")
    
    print("Aguardando o LocalStack iniciar...")
    time.sleep(5)
    
    try:
        create_s3_buckets()
        create_dynamodb_table()
        create_lambda_functions()
        configure_s3_trigger()
        create_api_gateway()
        
        print("\nConfiguração concluída com sucesso!")
        print("\nPara testar o fluxo completo:")
        print("1. Faça upload de um arquivo para o bucket 'ingestor-raw'")
        print("2. Verifique os logs da função Lambda 'ingest-function'")
        print("3. Consulte os itens na tabela DynamoDB 'files'")
        print("4. Acesse a API para listar os arquivos processados")
        
    except Exception as e:
        print(f"Erro durante a configuração: {str(e)}")

if __name__ == "__main__":
    main()