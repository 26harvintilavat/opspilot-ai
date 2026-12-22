from typing import Literal

from pydantic import BaseModel


class ServerHealth(BaseModel):
    server: str
    status: Literal["ok"]
    aws_checked: bool
