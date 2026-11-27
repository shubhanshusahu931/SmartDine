from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.models.restaurant import Restaurant, RestaurantSettings
from app.schemas.auth import LoginRequest, Token, UserCreate, UserResponse, UserUpdate
from app.utils.security import verify_password, get_password_hash, create_access_token
from app.dependencies.auth import get_current_user, require_admin

router = APIRouter(prefix="/api/auth", tags=["Authentication & Staff"])

@router.post("/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive. Contact management.",
        )
    
    token = create_access_token({
        "user_id": user.id,
        "email": user.email,
        "role": user.role,
        "restaurant_id": user.restaurant_id
    })
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "restaurant_id": user.restaurant_id,
        "user_id": user.id,
        "full_name": user.full_name
    }

@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/users", response_model=UserResponse)
def create_staff_user(
    payload: UserCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )
    
    restaurant_id = current_user.restaurant_id
    if current_user.role == UserRole.SUPER_ADMIN and payload.restaurant_id:
        restaurant_id = payload.restaurant_id

    new_user = User(
        restaurant_id=restaurant_id,
        full_name=payload.full_name,
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        role=payload.role,
        phone=payload.phone,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.get("/users", response_model=List[UserResponse])
def list_staff_users(
    role: Optional[str] = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    query = db.query(User).filter(User.restaurant_id == current_user.restaurant_id)
    if role:
        query = query.filter(User.role == role)
    return query.all()

@router.put("/users/{user_id}", response_model=UserResponse)
def update_staff_user(
    user_id: int,
    payload: UserUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id,
        User.restaurant_id == current_user.restaurant_id
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="Staff user not found")
    
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role is not None:
        user.role = payload.role
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.password:
        user.hashed_password = get_password_hash(payload.password)
        
    db.commit()
    db.refresh(user)
    return user

@router.delete("/users/{user_id}")
def delete_staff_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id,
        User.restaurant_id == current_user.restaurant_id
    ).first()
    if not user:
        raise HTTPException(status_code=404, detail="Staff user not found")
    
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")
        
    db.delete(user)
    db.commit()
    return {"message": "Staff member deleted successfully"}
