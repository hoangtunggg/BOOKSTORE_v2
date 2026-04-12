from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class GenerateReq(BaseModel):
    message: str
    context: str = ""
    max_tokens: int = 256


@app.post('/generate')
def generate(req: GenerateReq):
    msg = req.message.strip()
    return {"text": f"Dựa trên nhu cầu của bạn: '{msg}', NovaMart gợi ý bạn xem các sản phẩm phù hợp trong danh sách đề xuất."}


@app.get('/health')
def health():
    return {"status": "ok", "service": "model-runtime"}
