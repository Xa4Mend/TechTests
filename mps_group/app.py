from aws_cdk import core
from mps_group.src.infra.data_pipeline_stack import DataPipelineStack

app = core.App()
DataPipelineStack(app, "DataPipelineStack")
app.synth()