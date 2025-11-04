import boto3
import json
from botocore.exceptions import ClientError

class AwsAssumeRole:
    def __init__(self, secret_name, region_name='us-east-1'):
        self.secret_name = secret_name
        self.region_name = region_name
        self.session = self._assume_role_session()

    def _get_secret(self):
        client = boto3.client('secretsmanager', region_name=self.region_name)
        try:
            get_secret_value_response = client.get_secret_value(SecretId=self.secret_name)
            secret = get_secret_value_response['SecretString']
            return json.loads(secret)
        except ClientError as e:
            raise Exception(f"Unable to retrieve secret: {e}")

    def _assume_role_session(self):
        secret = self._get_secret()
        sts_client = boto3.client('sts', region_name=self.region_name)
        assumed_role = sts_client.assume_role(
            RoleArn=secret['role_arn'],
            RoleSessionName='AssumeRoleSession',
            DurationSeconds=3600
        )
        credentials = assumed_role['Credentials']
        session = boto3.Session(
            aws_access_key_id=credentials['AccessKeyId'],
            aws_secret_access_key=credentials['SecretAccessKey'],
            aws_session_token=credentials['SessionToken'],
            region_name=self.region_name
        )
        return session

    def resource(self, service_name, **kwargs):
        return self.session.resource(service_name, **kwargs)

    def client(self, service_name, **kwargs):
        return self.session.client(service_name, **kwargs)
