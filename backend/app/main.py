import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.modules.base.router import router as base_router
from app.modules.resource.router import router as res_router
from app.modules.reservation.router import router as resv_router
from app.modules.review.router import router as review_router
from app.modules.system.router import router as sys_router
from app.modules.stat.router import router as stat_router
from app.modules.compat.router import router as compat_router

# 标准Bearer JWT定义，官方推荐写法
security_schemes = {
    "BearerAuth": {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT"
    }
}

# 说明（2026-11-30 修复）：
# 原代码把 openapi_security_schemes / security 作为 FastAPI(...) 的关键字参数传入，
# 但 FastAPI 从未提供这两个参数，import 阶段就抛 TypeError，整个服务起不来。
# 正确做法是在 openapi() 里注入 securitySchemes，见文件末尾的 custom_openapi。
app = FastAPI(
    title="珠海文旅服务与游客评价数据系统后端API",
    description="数据库系统综合实践B类实验，珠海文旅项目后端接口",
    version="1.0.0",
    swagger_ui_parameters={"syntaxHighlight": False},
)

# CORS：放开前端常见端口（vite dev 5173 / 本项目 dev 5180 / preview 4173），
# 必须在 include_router 之前添加。
# allow_origin_regex 额外覆盖 localhost/127.0.0.1 任意端口与私网 IP，
# 便于答辩时用局域网地址或投屏访问，避免浏览器直接拦截导致白屏。
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:5180", "http://127.0.0.1:5180",
        "http://localhost:4173", "http://127.0.0.1:4173",
        "http://localhost:3000", "http://127.0.0.1:3000",
    ],
    allow_origin_regex=(
        r"^https?://("
        r"localhost|127\.0\.0\.1|\[::1\]"
        r"|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
        r"|192\.168\.\d{1,3}\.\d{1,3}"
        r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}"
        r")(:\d+)?$"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    from app.common.response import resp_success
    return resp_success(message="珠海文旅系统API服务正常运行")


@app.get("/api/health", tags=["运维自检"], summary="健康检查（联调第一步）")
def health():
    """
    联调说明文档里「自测先看 health」这一步此前是 404，这里补上。
    同时探一次数据库，把「服务活着但库连不上」和「服务正常」区分开，
    避免前端白屏时还要靠猜。
    """
    from datetime import datetime

    from app.common.db import SessionLocal
    from app.common.response import resp_success

    db_ok, db_msg, tables = False, "", 0
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        tables = int(db.execute(text(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'"
        )).scalar() or 0)
        db_ok, db_msg = True, "数据库连接正常"
    except Exception as e:                      # noqa: BLE001 —— 健康检查不能自己抛错
        db_msg = f"数据库连接失败：{e}"
    finally:
        db.close()

    return resp_success(
        data={
            "status": "ok" if db_ok else "degraded",
            "database": db_msg,
            "table_count": tables,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        },
        message="服务运行中" if db_ok else "服务运行中，但数据库不可用",
    )


logger = logging.getLogger("zhuhai.api")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    参数校验失败：把 FastAPI 默认的 {"detail": [...]} 归一成本项目统一的
    {code, message, data} 结构，前端只认这一套，不认 detail。

    例：漏传 visitor_count 时，原来前端只能看到 422 与一坨英文，
    现在可以直接提示「请求参数不合法：visitor_count 缺少必填参数」。
    """
    errors = exc.errors() or []
    first = errors[0] if errors else {}
    loc = [str(x) for x in first.get("loc", []) if x not in ("query", "body", "path")]
    field = ".".join(loc) or "参数"
    return JSONResponse(
        status_code=422,
        content={
            "code": 422,
            "message": f"请求参数不合法：{field} {first.get('msg', '校验未通过')}",
            "data": {"errors": [{"field": ".".join(str(x) for x in e.get("loc", [])),
                                 "msg": e.get("msg", "")} for e in errors]},
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """
    兜底异常：未捕获错误不再返回裸 "Internal Server Error"，
    而是统一结构 + 服务端完整堆栈（日志里可查），便于答辩现场截图定位。
    """
    logger.exception("未处理异常 %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": f"服务器内部错误：{type(exc).__name__}", "data": None},
    )


app.include_router(base_router)
app.include_router(res_router)
app.include_router(resv_router)
app.include_router(review_router)
app.include_router(sys_router)
app.include_router(stat_router)
app.include_router(compat_router)


def custom_openapi():
    """
    在 OpenAPI 文档里补上 BearerAuth，Swagger UI 右上角才会出现 Authorize 按钮。
    （替代此前误传给 FastAPI() 的 openapi_security_schemes / security 参数）
    """
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    components = schema.setdefault("components", {})
    components.setdefault("securitySchemes", {}).update(security_schemes)
    schema.setdefault("security", [{"BearerAuth": []}])
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi

if __name__ == "__main__":
    import os
    import uvicorn

    # TLS/SSL 传输加密（可选）：设置 SSL_CERT_FILE / SSL_KEY_FILE 后以 HTTPS 启动。
    # 未配置时保持 HTTP，不影响本地演示与前端 VITE_API_BASE=http://localhost:8000/api。
    # 生成自签证书示例（仅测试用）：
    #   openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 365 -subj "/CN=localhost"
    ssl_cert = os.getenv("SSL_CERT_FILE", "").strip()
    ssl_key = os.getenv("SSL_KEY_FILE", "").strip()
    ssl_args = {"ssl_certfile": ssl_cert, "ssl_keyfile": ssl_key} if ssl_cert and ssl_key else {}

    uvicorn.run(app, host="0.0.0.0", port=8000, **ssl_args)
