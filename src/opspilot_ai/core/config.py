from typing import Annotated, Literal, Self

from pydantic import (
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
    SettingsError,
)

from opspilot_ai.core.exceptions import ConfigurationError

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]

Environment = Literal["development", "testing", "production"]

AWSRegion = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z]{2}(-[a-z0-9]+)+-[0-9]+$"),
]

AWSProfile = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
    ),
]

AWSPrincipalArn = Annotated[
    str,
    StringConstraints(pattern=r"^arn:aws:iam::[0-9]{12}:user/[A-Za-z0-9+=,.@_/-]+$"),
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="OPSPILOT_",
        extra="forbid",
        hide_input_in_errors=True,
    )

    # Application settings
    environment: Environment = "development"
    log_level: LogLevel = "INFO"

    # AWS authentication
    aws_profile: AWSProfile = "opspilot"

    # AWS region configuration
    aws_region: AWSRegion = "eu-central-1"

    aws_allowed_regions: tuple[AWSRegion, ...] = Field(
        default=("eu-central-1",),
        min_length=1,
    )

    # AWS client configuration
    aws_connect_timeout: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    aws_read_timeout: int = Field(
        default=15,
        ge=1,
        le=60,
    )

    aws_total_max_attempts: int = Field(
        default=3,
        ge=1,
        le=5,
    )

    aws_expected_principal_arn: AWSPrincipalArn | None = None

    @model_validator(mode="after")
    def validate_aws_region(self) -> Self:
        if self.aws_region not in self.aws_allowed_regions:
            raise ValueError("Default AWS region must be in allowed regions.")

        return self


def load_settings() -> Settings:
    try:
        return Settings()
    except (ValidationError, SettingsError):
        raise ConfigurationError(
            "Invalid OpsPilot configuration. Check environment settings."
        ) from None
