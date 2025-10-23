import json
import boto3
import hashlib
import datetime
import os
from urllib.parse import unquote_plus

endpoint_url = 'http://localhost:4567'
if os.environ.get('AWS_ENDPOINT_URL'):
    endpoint_url = os.environ.get('AWS_ENDPOINT_URL')

s3_client = boto3.client('s3', endpoint_url=endpoint_url)
dynamodb = boto3.resource('dynamodb', endpoint_url=endpoint_url)
table = dynamodb.Table('files')

def calculate_checksum(bucket, key):
    response = s3_client.get_object(Bucket=bucket, Key=key)
    sha256_hash = hashlib.sha256()
    for chunk in iter(lambda: response['Body'].read(4096), b''):
        sha256_hash.update(chunk)
    return sha256_hash.hexdigest()

def lambda_handler(event, context):
    for record in event['Records']:
        bucket = record['s3']['bucket']['name']
        key = unquote_plus(record['s3']['object']['key'])
        
        try:
            response = s3_client.head_object(Bucket=bucket, Key=key)
            size = response['ContentLength']
            etag = response['ETag'].strip('"')
            content_type = response.get('ContentType', 'application/octet-stream')
            
            checksum = calculate_checksum(bucket, key)
            
            item_id = f"file#{key}"
            item = {
                'pk': item_id,
                'bucket': bucket,
                'key': key,
                'size': size,
                'etag': etag,
                'contentType': content_type,
                'checksum': checksum,
                'status': 'RAW',
                'createdAt': datetime.datetime.now().isoformat()
            }
            
            table.put_item(Item=item)
            
            dest_bucket = 'ingestor-processed'
            s3_client.copy_object(
                CopySource={'Bucket': bucket, 'Key': key},
                Bucket=dest_bucket,
                Key=key
            )
            
            s3_client.delete_object(Bucket=bucket, Key=key)
            
            processed_at = datetime.datetime.now().isoformat()
            table.update_item(
                Key={'pk': item_id},
                UpdateExpression='SET #status = :status, processedAt = :processedAt',
                ExpressionAttributeNames={'#status': 'status'},
                ExpressionAttributeValues={
                    ':status': 'PROCESSED',
                    ':processedAt': processed_at
                }
            )
            
            return {
                'statusCode': 200,
                'body': json.dumps({
                    'message': 'Arquivo processado com sucesso',
                    'id': item_id,
                    'processedAt': processed_at
                })
            }
            
        except Exception as e:
            print(f"Erro ao processar arquivo {key}: {str(e)}")
            return {
                'statusCode': 500,
                'body': json.dumps({
                    'message': f'Erro ao processar arquivo: {str(e)}'
                })
            }