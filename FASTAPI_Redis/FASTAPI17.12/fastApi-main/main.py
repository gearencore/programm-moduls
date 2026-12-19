from pathlib import Path
import shutil

import uvicorn
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from redis.exceptions import RedisError

from services.redis_stats import get_visits, increment_visit

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI()
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


class Item(BaseModel):
    name: str
    price: float


class User(BaseModel):
    name: str
    items: dict[int, Item]


class Admin(User):
    password: str


user = User(name="Base", items={})
items = user.items


@app.get("/health", include_in_schema=False)
def health():
    return {"app": "fastapi-redis-visits"}


@app.get("/")
def read_root(request: Request):
    try:
        increment_visit()
        count = get_visits()
        status = True
    except RedisError:
        count = None
        status = False

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"items": items, "redis_status": status, "visit_count": count},
    )


@app.get("/visits")
def read_visits():
    try:
        return {"visits": get_visits()}
    except RedisError:
        raise HTTPException(status_code=503, detail="Redis недоступен")


@app.post("/upload/")
def upload_files(files: list[UploadFile] = File(...)):
    folder = BASE_DIR / "uploads"
    folder.mkdir(exist_ok=True)
    results = []

    for file in files:
        name = (file.filename or "").replace("\\", "/").split("/")[-1]
        if name in ("", ".", ".."):
            raise HTTPException(status_code=400, detail="Неверное имя файла")

        try:
            with (folder / name).open("xb") as target:
                shutil.copyfileobj(file.file, target)
        except FileExistsError:
            raise HTTPException(status_code=409, detail="Файл уже существует")

        results.append({"filename": name, "size": file.size})

    return {"message": "Files uploaded successfully", "files": results}


@app.post("/items/")
def create_item(item: Item):
    item_id = max(items, default=0) + 1
    items[item_id] = item
    return {"id": item_id, "item": item}


@app.get("/items/{item_id}")
def read_item(item_id: int):
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"id": item_id, "item": items[item_id]}


@app.put("/items/{item_id}")
def update_item(item_id: int, item: Item):
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    items[item_id] = item
    return {"message": "Item updated", "item": item}


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item deleted", "item": items.pop(item_id)}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=11000)
