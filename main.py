import json
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
from auth import router as auth_router

app = FastAPI()
DATA_FILE = "data.json"

class Item(BaseModel):
    name: str
    value: int

class ItemOut(Item):
    id: int

def load_items():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_items(items):
    with open(DATA_FILE, "w") as f:
        json.dump(items, f)

@app.post("/items", response_model=ItemOut, status_code=201)
def create_item(item: Item):
    items = load_items()
    next_id = max([int(i) for i in items.keys()], default=0) + 1
    items[str(next_id)] = item.dict()
    save_items(items)
    return {"id": next_id, **item.dict()}

@app.get("/items/{id}", response_model=ItemOut)
def get_item(id: int):
    items = load_items()
    item = items.get(str(id))
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"id": id, **item}

@app.put("/items/{id}", response_model=ItemOut)
def update_item(id: int, item: Item):
    items = load_items()
    if str(id) not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    items[str(id)] = item.dict()
    save_items(items)
    return {"id": id, **item.dict()}

@app.delete("/items/{id}", status_code=204)
def delete_item(id: int):
    items = load_items()
    if str(id) not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    items.pop(str(id))
    save_items(items)
    return

@app.get("/items", response_model=List[ItemOut])
def list_items():
    items = load_items()
    return [{"id": int(i), **item} for i, item in items.items()]

# Include auth endpoints
app.include_router(auth_router, prefix="/auth", tags=["auth"])