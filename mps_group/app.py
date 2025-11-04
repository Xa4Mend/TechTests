from aws_cdk import core
from src.infra.data_pipeline_stack import DataPipelineStack

app = core.App()
DataPipelineStack(app, "DataPipelineStack")
app.synth()