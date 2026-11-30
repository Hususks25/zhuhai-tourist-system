"""
统一接口返回格式
"""
from typing import Any
from fastapi.responses import JSONResponse

def resp_success(data: Any = None, message: str = "success") -> JSONResponse:
    return JSONResponse(content={
        "code":200,
        "message":message,
        "data":data
    })

def resp_fail(code:int=400, message:str="fail", data:Any=None) -> JSONResponse:
    return JSONResponse(content={
        "code":code,
        "message":message,
        "data":data
    })
