from pydantic import BaseModel, EmailStr, Field

class RegisterValidation(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=6)
    confirm_password: str

class LoginValidation(BaseModel):
    email: EmailStr
    password: str
