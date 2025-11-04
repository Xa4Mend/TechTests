import boto3
import time

def run_athena_query(query, database, output_location, workgroup='primary', region='us-east-1'):
    client = boto3.client('athena', region_name=region)
    response = client.start_query_execution(
        QueryString=query,
        QueryExecutionContext={
            'Database': database
        },
        ResultConfiguration={
            'OutputLocation': output_location
        },
        WorkGroup=workgroup
    )
    query_execution_id = response['QueryExecutionId']

    # Wait for query to complete
    while True:
        result = client.get_query_execution(QueryExecutionId=query_execution_id)
        state = result['QueryExecution']['Status']['State']
        if state in ['SUCCEEDED', 'FAILED', 'CANCELLED']:
            break
        time.sleep(2)

    if state != 'SUCCEEDED':
        raise Exception(f"Query failed or was cancelled: {state}")

    # Fetch results
    results = client.get_query_results(QueryExecutionId=query_execution_id)
    return results
