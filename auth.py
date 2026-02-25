from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from passlib.context import CryptContext
from typing import Optional
import jwt
import os
import json
from datetime import datetime, timedelta

USERS_FILE = "users.json"
JWT_SECRET = os.getenv("JWT_SECRET", "testsecret")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

class User(BaseModel):
    username: str
    password: str
    is_admin: bool = False
    is_active: bool = True

class UserOut(BaseModel):
    username: str
    is_admin: bool
    is_active: bool

class Token(BaseModel):
    access_token: str
    token_type: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

class RegisterRequest(BaseModel):
    username: str
    password: str

# --- User file helpers ---
def load_users():
    if not os.path.exists(USERS_FILE) or os.stat(USERS_FILE).st_size == 0:
        # Create default admin
        admin = {
            "admin": {
                "username": "admin",
                "password": pwd_context.hash("admin"),
                "is_admin": True,
                "is_active": True
            }
        }
        save_users(admin)
        return admin
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f)

def authenticate_user(username, password):
    users = load_users()
    user = users.get(username)
    if not user or not user["is_active"]:
        return None
    if not pwd_context.verify(password, user["password"]):
        return None
    return user

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        users = load_users()
        user = users.get(username)
        if not user or not user["is_active"]:
            raise HTTPException(status_code=401, detail="Inactive user")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

def get_current_admin_user(user: dict = Depends(get_current_user)):
    if not user["is_admin"]:
        raise HTTPException(status_code=403, detail="Admin required")
    return user

# --- Endpoints ---
@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect username, password, or inactive user")
    access_token = create_access_token(data={"sub": user["username"]})
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/register", response_model=UserOut)
def register(req: RegisterRequest):
    users = load_users()
    if req.username in users:
        raise HTTPException(status_code=400, detail="Username already exists")
    users[req.username] = {
        "username": req.username,
        "password": pwd_context.hash(req.password),
        "is_admin": False,
        "is_active": True
    }
    save_users(users)
    return {"username": req.username, "is_admin": False, "is_active": True}

@router.post("/change-password")
def change_password(req: ChangePasswordRequest, user: dict = Depends(get_current_user)):
    users = load_users()
    if not pwd_context.verify(req.old_password, user["password"]):
        raise HTTPException(status_code=400, detail="Old password incorrect")
    users[user["username"]]["password"] = pwd_context.hash(req.new_password)
    save_users(users)
    return {"msg": "Password changed"}

@router.post("/deactivate-me")
def deactivate_me(user: dict = Depends(get_current_user)):
    users = load_users()
    users[user["username"]]["is_active"] = False
    save_users(users)
    return {"msg": "Account deactivated"}

@router.post("/reactivate/{username}")
def reactivate_user(username: str, admin: dict = Depends(get_current_admin_user)):
    users = load_users()
    if username not in users:
        raise HTTPException(status_code=404, detail="User not found")
    users[username]["is_active"] = True
    save_users(users)
    return {"msg": f"User {username} reactivated"}
