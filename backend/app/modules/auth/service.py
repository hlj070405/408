from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password, create_access_token
from app.modules.auth.dao import AuthDAO
from app.modules.auth.models import User
from app.modules.auth.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse


class AuthService:
    def __init__(self, db: AsyncSession):
        self.dao = AuthDAO(db)

    async def register(self, req: RegisterRequest) -> UserResponse:
        if await self.dao.get_user_by_username(req.username):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")
        if await self.dao.get_user_by_email(req.email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="邮箱已注册")

        user = User(
            username=req.username,
            email=req.email,
            hashed_password=hash_password(req.password),
            nickname=req.nickname or req.username,
        )
        user = await self.dao.create_user(user)
        return UserResponse.model_validate(user)

    async def login(self, req: LoginRequest) -> TokenResponse:
        user = await self.dao.get_user_by_username(req.username)
        if not user or not verify_password(req.password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账户已禁用")

        token = create_access_token(subject=str(user.id))
        return TokenResponse(access_token=token)

    async def get_profile(self, user_id: int) -> UserResponse:
        user = await self.dao.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        return UserResponse.model_validate(user)
