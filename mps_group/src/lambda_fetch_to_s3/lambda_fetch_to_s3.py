import json
import urllib3
import boto3
import os
import pandas as pd

def lambda_handler(event, context):
    http = urllib3.PoolManager()
    api_url = 'https://randomuser.me/api/?results=100'
    response = http.request('GET', api_url)
    data = json.loads(response.data.decode('utf-8'))
    # Normalize the nested fields so columns are expanded, not dictionaries
    df = pd.json_normalize(
        data['results'],
        sep='_'
    )
    data_clean = df.to_dict(orient='records')

    s3 = boto3.client('s3')
    bucket = os.environ['TARGET_BUCKET']
    key = 'random_users.json'
    s3.put_object(Bucket=bucket, Key=key, Body=json.dumps(data_clean))

    return {
        'statusCode': 200,
        'body': json.dumps('Data fetched and stored in S3')
    }