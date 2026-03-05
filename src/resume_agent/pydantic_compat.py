import json
from typing import Any, Type

# 兼容Pydantic v1和v2的模型验证和序列化函数
def model_validate_compat(model_cls: Type[Any], data: dict) -> Any:
    if hasattr(model_cls, "model_validate"):
        return model_cls.model_validate(data)
    return model_cls.parse_obj(data)


def model_dump_json_compat(instance: Any, **kwargs: Any) -> str:
    if hasattr(instance, "model_dump_json"):
        return instance.model_dump_json(**kwargs)

    indent = kwargs.get("indent")
    ensure_ascii = kwargs.get("ensure_ascii", True)
    return json.dumps(instance.dict(), indent=indent, ensure_ascii=ensure_ascii)

# 如果是Pydantic v2的模型，使用model_dump；如果是v1的模型，使用dict方法获取字典表示。
def model_dump_compat(instance: Any, **kwargs: Any) -> dict:
    if hasattr(instance, "model_dump"):
        return instance.model_dump(**kwargs)
    return instance.dict(**kwargs)
