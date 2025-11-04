from aws_cdk import App
from src.infra.data_pipeline_stack import DataPipelineStack

app = App()
DataPipelineStack(app, "DataPipelineStack")
app.synth()