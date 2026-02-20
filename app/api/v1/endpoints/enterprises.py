from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.db.session import get_db
from app.db.crud import crud_enterprise
from app.db.models import User
from app.schemas.enterprise import EnterpriseCreate, EnterpriseUpdate, EnterpriseResponse, EnterpriseListResponse
from app.api.deps import get_current_active_user, get_current_admin_user

router = APIRouter()

@router.post(
    "/",
    response_model=EnterpriseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建新企业",
    description="""
    创建一个新的企业记录。
    
    **权限要求**: 需要管理员权限
    
    **请求示例**:
    ```json
    {
        "name": "示例科技有限公司",
        "description": "一家专注于AI技术的创新企业",
        "industry": "科技",
        "scale": "51-200",
        "status": "active",
        "address": "北京市海淀区中关村大街1号",
        "contact_person": "张经理",
        "contact_phone": "13800138000",
        "contact_email": "contact@example.com",
        "website": "https://example.com",
        "package_type": "企业版"
    }
    ```
    """,
    responses={
        201: {"description": "企业创建成功"},
        400: {"description": "企业名称已存在"},
        401: {"description": "未授权"},
        403: {"description": "无权限"}
    }
)
def create_enterprise(
    enterprise: EnterpriseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    db_enterprise = crud_enterprise.get_by_name(db, name=enterprise.name)
    if db_enterprise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="企业名称已存在"
        )
    
    return crud_enterprise.create(db=db, enterprise=enterprise)

@router.get(
    "/",
    response_model=EnterpriseListResponse,
    summary="获取企业列表",
    description="""
    获取企业列表，支持分页和筛选。
    
    **权限要求**: 需要登录
    
    **查询参数**:
    - `page`: 页码，从1开始
    - `page_size`: 每页数量，最大100
    - `status`: 按状态筛选 (active/inactive/suspended)
    - `industry`: 按行业筛选
    - `search`: 搜索关键词（匹配企业名称、行业、描述）
    """,
    responses={
        200: {"description": "成功获取企业列表"},
        401: {"description": "未授权"}
    }
)
def get_enterprises(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    status: Optional[str] = Query(None, description="状态筛选"),
    industry: Optional[str] = Query(None, description="行业筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    skip = (page - 1) * page_size
    enterprises = crud_enterprise.get_multi(
        db, skip=skip, limit=page_size,
        status=status, industry=industry, search=search
    )
    total = crud_enterprise.get_count(db, status=status, industry=industry)
    return EnterpriseListResponse(
        items=[EnterpriseResponse.model_validate(e) for e in enterprises],
        total=total,
        page=page,
        page_size=page_size
    )

@router.get(
    "/{enterprise_id}",
    response_model=EnterpriseResponse,
    summary="获取企业详情",
    description="""
    根据ID获取企业详细信息。
    
    **权限要求**: 需要登录，普通用户只能查看自己所属企业
    """,
    responses={
        200: {"description": "成功获取企业详情"},
        401: {"description": "未授权"},
        403: {"description": "无权限查看该企业"},
        404: {"description": "企业不存在"}
    }
)
def get_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    db_enterprise = crud_enterprise.get(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    if not current_user.is_admin and current_user.enterprise_id != enterprise_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限查看该企业信息"
        )
    
    return db_enterprise

@router.put(
    "/{enterprise_id}",
    response_model=EnterpriseResponse,
    summary="更新企业信息",
    description="""
    更新指定企业的信息。
    
    **权限要求**: 需要管理员权限
    """,
    responses={
        200: {"description": "企业更新成功"},
        400: {"description": "企业名称已存在"},
        401: {"description": "未授权"},
        403: {"description": "无权限"},
        404: {"description": "企业不存在"}
    }
)
def update_enterprise(
    enterprise_id: int,
    enterprise: EnterpriseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    db_enterprise = crud_enterprise.get(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    if enterprise.name and enterprise.name != db_enterprise.name:
        if crud_enterprise.get_by_name(db, enterprise.name):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="企业名称已存在"
            )
    
    return crud_enterprise.update(db=db, enterprise_id=enterprise_id, enterprise=enterprise)

@router.delete(
    "/{enterprise_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除企业",
    description="""
    删除指定企业（软删除）。
    
    **权限要求**: 需要管理员权限
    
    **注意**: 删除后企业数据仍保留在数据库中，只是标记为已删除
    """,
    responses={
        204: {"description": "企业删除成功"},
        401: {"description": "未授权"},
        403: {"description": "无权限"},
        404: {"description": "企业不存在"}
    }
)
def delete_enterprise(
    enterprise_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin_user)
):
    db_enterprise = crud_enterprise.get(db, enterprise_id=enterprise_id)
    if db_enterprise is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="企业不存在"
        )
    
    crud_enterprise.delete(db=db, enterprise_id=enterprise_id)
    return None
