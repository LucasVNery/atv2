import json
import boto3
import os
from datetime import datetime

endpoint_url = 'http://localhost:4567'
if os.environ.get('AWS_ENDPOINT_URL'):
    endpoint_url = os.environ.get('AWS_ENDPOINT_URL')

dynamodb = boto3.resource('dynamodb', endpoint_url=endpoint_url)
table = dynamodb.Table('files')

def lambda_handler(event, context):
    http_method = event.get('httpMethod', '')
    path = event.get('path', '')
    query_params = event.get('queryStringParameters', {}) or {}
    
    if http_method == 'GET' and path == '/files':
        return list_files(query_params)
    
    elif http_method == 'GET' and path.startswith('/files/'):
        file_id = path.split('/')[-1]
        return get_file(file_id)
    
    else:
        return {
            'statusCode': 404,
            'body': json.dumps({'message': 'Rota não encontrada'})
        }

def list_files(query_params):
    status = query_params.get('status')
    from_date = query_params.get('from')
    to_date = query_params.get('to')
    
    limit = min(int(query_params.get('limit', 100)), 100)
    
    scan_kwargs = {
        'Limit': limit
    }
    
    filter_expressions = []
    expression_attr_values = {}
    
    if status:
        filter_expressions.append('#status = :status')
        expression_attr_values[':status'] = status
    
    if from_date:
        filter_expressions.append('processedAt >= :from_date')
        expression_attr_values[':from_date'] = from_date
    
    if to_date:
        filter_expressions.append('processedAt <= :to_date')
        expression_attr_values[':to_date'] = to_date
    
    if filter_expressions:
        scan_kwargs['FilterExpression'] = ' AND '.join(filter_expressions)
        scan_kwargs['ExpressionAttributeValues'] = expression_attr_values
        
        if status:
            scan_kwargs['ExpressionAttributeNames'] = {'#status': 'status'}
    
    try:
        response = table.scan(**scan_kwargs)
        items = response.get('Items', [])
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'count': len(items),
                'items': items
            }, default=str)
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'message': f'Erro ao listar arquivos: {str(e)}'})
        }

def get_file(file_id):
    try:
        response = table.get_item(Key={'pk': file_id})
        item = response.get('Item')
        
        if not item:
            return {
                'statusCode': 404,
                'body': json.dumps({'message': 'Arquivo não encontrado'})
            }
        
        return {
            'statusCode': 200,
            'body': json.dumps(item, default=str)
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'message': f'Erro ao obter arquivo: {str(e)}'})
        }