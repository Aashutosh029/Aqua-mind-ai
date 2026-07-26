"""
Reusable API Client module for AquaMind AI Frontend.
Encapsulates HTTP request handlers, auth header injection, request/response interceptors, and automatic retries.
"""
import requests
from typing import Dict, Any, Optional, List, Callable
from urllib3.util import Retry
from requests.adapters import HTTPAdapter
from app.utils.errors import APIClientError
from app.utils.logger import get_logger

logger = get_logger("aquamind.api_client")


class APIResponse:
    """
    Unified Response wrapper containing parsed body and status code.
    """
    def __init__(self, status_code: int, json_data: Dict[str, Any]) -> None:
        self.status_code = status_code
        self.data = json_data

    @property
    def is_success(self) -> bool:
        """Returns True if the response is in the 2xx success range."""
        return 200 <= self.status_code < 300


class APIClient:
    """
    Wrapper for sending HTTP queries to the backend.
    Maintains a requests.Session to persist headers and leverage connection pooling.
    """
    def __init__(self, base_url: str, timeout_seconds: int = 10) -> None:
        """
        Initializes the client with configurations.
        
        Args:
            base_url: Root backend endpoint prefix.
            timeout_seconds: Timeout configuration for connection and read phases.
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout_seconds
        self.session = requests.Session()

        # Mount Connection Adapters with Automatic Retry Capabilities
        retries = Retry(
            total=3,
            backoff_factor=0.3,
            status_forcelist=[500, 502, 503, 504],
            raise_on_status=False
        )
        adapter = HTTPAdapter(max_retries=retries)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        # Extensible Interceptor lists
        self.request_interceptors: List[Callable[[str, str, Dict[str, Any]], None]] = []
        self.response_interceptors: List[Callable[[APIResponse], None]] = []

    def _build_url(self, endpoint: str) -> str:
        """Resolves target URL endpoints correctly."""
        return f"{self.base_url}/{endpoint.lstrip('/')}"

    def _get_headers(self, token: Optional[str] = None, is_json: bool = True) -> Dict[str, str]:
        """Compiles common headers and authorization tokens."""
        headers = {
            "Accept": "application/json"
        }
        if is_json:
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def _handle_request(self, method: str, endpoint: str, **kwargs) -> APIResponse:
        """
        Under-the-hood orchestrator executing requests and processing exceptions.
        """
        url = self._build_url(endpoint)
        token = kwargs.pop("token", None)
        
        # 1. Initialize headers & timeout parameters
        is_json = "data" not in kwargs
        headers = self._get_headers(token, is_json=is_json)
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", headers)
        
        # 2. Run Request Interceptors (can modify headers, params, body, etc. in kwargs)
        for interceptor in self.request_interceptors:
            try:
                interceptor(method, url, kwargs)
            except Exception as e:
                logger.error(f"Request interceptor error: {e}")

        logger.debug(f"API Request: {method} {url}")
        
        try:
            response = self.session.request(method, url, **kwargs)
            
            # Read JSON body safely
            try:
                response_json = response.json()
            except ValueError:
                response_json = {"detail": response.text or "Empty Response Body"}

            api_response = APIResponse(response.status_code, response_json)
            
            # 3. Run Response Interceptors (e.g. logs metrics, token validation checks)
            for interceptor in self.response_interceptors:
                try:
                    interceptor(api_response)
                except Exception as e:
                    logger.error(f"Response interceptor error: {e}")
            
            if not api_response.is_success:
                self._map_and_raise_error(api_response)
                
            return api_response

        except requests.exceptions.Timeout as e:
            raise APIClientError("API connection timed out.", status_code=504, original_exception=e)
        except requests.exceptions.ConnectionError as e:
            raise APIClientError("Failed to connect to the backend server.", status_code=503, original_exception=e)
        except requests.exceptions.RequestException as e:
            raise APIClientError("HTTP request failed.", status_code=500, original_exception=e)

    def _map_and_raise_error(self, api_response: APIResponse) -> None:
        """Centralized exception mapping based on response status codes."""
        status = api_response.status_code
        data = api_response.data
        
        # Extract error messages safely
        if isinstance(data, dict):
            error_msg = data.get("detail", "An unexpected API error occurred.")
        else:
            error_msg = str(data)
            
        if status == 401:
            raise APIClientError(f"Unauthorized access: {error_msg}", status_code=status)
        elif status == 403:
            raise APIClientError(f"Access forbidden: {error_msg}", status_code=status)
        elif status == 404:
            raise APIClientError(f"Resource not found: {error_msg}", status_code=status)
        elif status == 422:
            raise APIClientError(f"Validation failure: {error_msg}", status_code=status)
        else:
            raise APIClientError(f"API Request failed with status {status}: {error_msg}", status_code=status)

    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, token: Optional[str] = None) -> APIResponse:
        """
        Executes a GET query.
        """
        return self._handle_request("GET", endpoint, params=params, token=token)

    def post(
        self, 
        endpoint: str, 
        json_data: Optional[Dict[str, Any]] = None, 
        data: Optional[Dict[str, Any]] = None, 
        token: Optional[str] = None
    ) -> APIResponse:
        """
        Executes a POST query. Supports sending JSON or Form urlencoded data.
        """
        if data is not None:
            return self._handle_request("POST", endpoint, data=data, token=token)
        return self._handle_request("POST", endpoint, json=json_data, token=token)

    def put(self, endpoint: str, json_data: Optional[Dict[str, Any]] = None, token: Optional[str] = None) -> APIResponse:
        """
        Executes a PUT query.
        """
        return self._handle_request("PUT", endpoint, json=json_data, token=token)

    def delete(self, endpoint: str, token: Optional[str] = None) -> APIResponse:
        """
        Executes a DELETE query.
        """
        return self._handle_request("DELETE", endpoint, token=token)

# Instantiate centralized api client
from app.config.settings import settings
api_client = APIClient(base_url=settings.BACKEND_API_URL, timeout_seconds=settings.REQUEST_TIMEOUT)

