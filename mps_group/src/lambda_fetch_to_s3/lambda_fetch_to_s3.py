import json
import urllib3
import boto3
import os
import pandas as pd
from io import StringIO

def lambda_handler(event, context):
    http = urllib3.PoolManager()
    key = 'random_users.csv'
    api_url = 'https://randomuser.me/api/?results=100'
    response = http.request('GET', api_url)
    data = json.loads(response.data.decode('utf-8'))
    # Normalize the nested fields so columns are expanded, not dictionaries
    df = pd.json_normalize(
        data['results'],
        sep='_'
    )
    buffer = StringIO()
    df.to_csv(buffer, index=False)
    data_clean = buffer.getvalue()

    s3 = boto3.client('s3')
    glue = boto3.client('glue')
    bucket = os.environ['TARGET_BUCKET']
    crawler_name = os.environ['CRAWLER_NAME']
    
    s3.put_object(Bucket=bucket, Key=key, Body=data_clean)
    glue.start_crawler(Name=crawler_name)
    return {
        'statusCode': 200,
        'body': json.dumps('Data fetched and stored in S3')
    }