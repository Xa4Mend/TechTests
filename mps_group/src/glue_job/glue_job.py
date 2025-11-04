import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job

args = getResolvedOptions(sys.argv, ['JOB_NAME'])
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args['JOB_NAME'], args)

# Read data from S3
input_path = 's3://{bucket}/random_users.json'  # Replace {bucket} with your bucket name or pass as param
input_df = spark.read.json(input_path)

# Example transformation: flatten results
from pyspark.sql.functions import explode
users_df = input_df.select(explode('results').alias('user')).select('user.*')

# Write to S3 in Parquet format
output_path = 's3://{bucket}/processed/'  # Replace {bucket} with your bucket name or pass as param
users_df.write.mode('overwrite').parquet(output_path)

job.commit()
