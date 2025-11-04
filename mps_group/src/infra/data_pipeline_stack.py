
from aws_cdk import (
    Stack,
    Duration,
    aws_s3 as s3,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_events as events,
    aws_events_targets as targets,
    aws_glue as glue,
    aws_s3_notifications as s3n,
    aws_athena as athena,
    CfnOutput
)
from constructs import Construct
class DataPipelineStack(Stack):
    def __init__(self, scope: Construct, id: str, **kwargs):
        super().__init__(scope, id, **kwargs)

        # S3 Bucket
        bucket = s3.Bucket(self, 'random-user-bucket')

        # Lambda Role
        lambda_role = iam.Role(self, 'LambdaRole',
            assumed_by=iam.ServicePrincipal('lambda.amazonaws.com'),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name('service-role/AWSLambdaBasicExecutionRole')
            ]
        )
        bucket.grant_read_write(lambda_role)

        # Use a public Lambda Layer for pandas (Klayers example)
        pandas_layer = _lambda.LayerVersion.from_layer_version_arn(
            self, "PandasLayer",
            layer_version_arn="arn:aws:lambda:us-east-1:336392948345:layer:AWSSDKPandas-Python39:31"
        )

        # Glue Crawler Role (Lake Formation)
        glue_lf_role = iam.Role(self, 'GlueLFRole',
            assumed_by=iam.ServicePrincipal('glue.amazonaws.com'),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name('service-role/AWSGlueServiceRole')
            ]
        )
        bucket.grant_read_write(glue_lf_role)
        # lakeformation.CfnPermissions(self, 'LFGrant',
        #     data_lake_principal=lakeformation.CfnPermissions.DataLakePrincipalProperty(
        #         data_lake_principal_identifier=glue_lf_role.role_arn
        #     ),
        #     resource=lakeformation.CfnPermissions.ResourceProperty(
        #         data_location_resource=lakeformation.CfnPermissions.DataLocationResourceProperty(
        #             s3_resource=bucket.bucket_arn,
        #             catalog_id=core.Aws.ACCOUNT_ID
        #         )
        #     ),
        #     permissions=["DATA_LOCATION_ACCESS"]
        # )

        # Glue Database
        glue_db = glue.CfnDatabase(self, 'RandomUserDB',
            catalog_id=self.account,
            database_input={
                'name': 'randomuserdb'
            }

        )

        classifier_name = "randomuser_csv_classifier"

        # Glue CSV Classifier for Crawler
        csv_classifier = glue.CfnClassifier(self, 'RandomUserCSVClassifier',
            csv_classifier=glue.CfnClassifier.CsvClassifierProperty(
                name=classifier_name,
                delimiter=',',
                quote_symbol='"',
                contains_header='PRESENT'
            )
        )


        # Glue Crawler
        glue_crawler = glue.CfnCrawler(self, 'RandomUserCrawler',
            role=glue_lf_role.role_arn,
            database_name=glue_db.ref,
            targets={
                's3Targets': [{ 'path': bucket.bucket_name }]
            },
            classifiers=[classifier_name],
            schedule=None
        )

        # Glue Job
        glue_job = glue.CfnJob(self, 'RandomUserJob',
            role=glue_lf_role.role_arn,
            command={
                'name': 'glueetl',
                'scriptLocation': f's3://{bucket.bucket_name}/scripts/glue_job.py',
                'pythonVersion': '3'
            },
            default_arguments={
                '--TempDir': f's3://{bucket.bucket_name}/temp/',
                '--job-language': 'python'
            },
            glue_version='3.0',
            max_capacity=2.0
        )
        lambda_role.add_to_policy(iam.PolicyStatement(
            actions=['glue:StartCrawler'],
            resources=["*"]
        ))

        # Lambda function using the layer
        lambda_fn = _lambda.Function(
            self, "FetchToS3Lambda",
            runtime=_lambda.Runtime.PYTHON_3_9,
            handler="lambda_fetch_to_s3.lambda_handler",
            code=_lambda.Code.from_asset("src/lambda_fetch_to_s3"),
            environment={
                "TARGET_BUCKET": bucket.bucket_name,
                "CRAWLER_NAME": glue_crawler.ref
            },
            layers=[pandas_layer],
            timeout=Duration.seconds(30),
            role=lambda_role
        )
        # S3 Event Notification to trigger Glue Crawler
        notification = s3n.LambdaDestination(lambda_fn)
        bucket.add_event_notification(s3.EventType.OBJECT_CREATED, notification)

        # Athena Workgroup
        athena_workgroup = athena.CfnWorkGroup(self, 'AthenaWorkGroup',
            name='randomuser_workgroup',
            work_group_configuration=athena.CfnWorkGroup.WorkGroupConfigurationProperty(
                result_configuration=athena.CfnWorkGroup.ResultConfigurationProperty(
                    output_location=f's3://{bucket.bucket_name}/athena-results/'
                )
            )
        )

        # Outputs
        
        CfnOutput(self, 'S3Bucket', value=bucket.bucket_name)
        CfnOutput(self, 'LambdaFunction', value=lambda_fn.function_name)
        CfnOutput(self, 'GlueDatabase', value=glue_db.ref)
        CfnOutput(self, 'GlueCrawlerName', value=glue_crawler.ref)
        CfnOutput(self, 'GlueJobName', value=glue_job.ref)
        CfnOutput(self, 'AthenaWorkGroupOutput', value=athena_workgroup.name)
