import gradio as gr
from backend.main import app as fastapi_app

# Minimal Gradio wrapper so Hugging Face's free Gradio SDK hosts your FastAPI app
with gr.Blocks() as demo:
    gr.Markdown("## NaijaQSR Intelligence is running via FastAPI")

app = gr.mount_gradio_app(fastapi_app, demo, path="/gradio")
