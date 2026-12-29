from threading import Lock

from boto3.session import Session
from botocore.client import BaseClient
from botocore.config import Config

from opspilot_ai.core.config import Settings
from opspilot_ai.core.exceptions import ConfigurationError, IntegrationError
from opspilot_ai.integrations.aws.errors import aws_error_boundary
from opspilot_ai.integrations.aws.session import create_aws_session

SUPPORTED_SERVICES = frozenset(
    {
        "sts",
        "ec2",
        "s3",
        "cloudwatch",
    }
)


class AWSClientManager:
    """Manage reusable AWS clients."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings.model_copy(deep=True)
        self._session: Session | None = None
        self._clients: dict[tuple[str, str], BaseClient] = {}
        self._lock = Lock()
        self._closed = False

    def _build_client_config(self) -> Config:
        return Config(
            connect_timeout=self._settings.aws_connect_timeout,
            read_timeout=self._settings.aws_read_timeout,
            retries={
                "mode": "standard",
                "total_max_attempts": (self._settings.aws_total_max_attempts),
            },
            ignore_configured_endpoint_urls=True,
        )

    def get_client(
        self,
        service_name: str,
        region: str | None = None,
    ) -> BaseClient:
        selected_region = self._settings.aws_region if region is None else region

        if service_name not in SUPPORTED_SERVICES:
            raise ConfigurationError("Unsupported AWS service.")

        if selected_region not in self._settings.aws_allowed_regions:
            raise ConfigurationError("AWS region is not allowed.")

        cache_key = (service_name, selected_region)

        with self._lock:
            if self._closed:
                raise IntegrationError("AWS client manager is closed.")

            if cache_key in self._clients:
                return self._clients[cache_key]

            with aws_error_boundary():
                if self._session is None:
                    self._session = create_aws_session(self._settings)

                client = self._session.client(
                    service_name=service_name,
                    region_name=selected_region,
                    config=self._build_client_config(),
                )

            self._clients[cache_key] = client

            return client

    def close(self) -> None:
        """Close cached clients after requests have finished."""

        with self._lock:
            self._closed = True

            for client in self._clients.values():
                client.close()

            self._clients.clear()
            self._session = None
