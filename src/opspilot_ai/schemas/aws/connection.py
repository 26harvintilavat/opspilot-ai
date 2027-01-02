from typing import Literal

from pydantic import BaseModel


class AWSConnectionResult(BaseModel):
    """Structured AWS connectivity check result."""

    status: Literal["connected", "error"]
    region: str
    identity_verified: bool = False
    account_id_masked: str | None = None
    error_code: str | None = None
    message: str
