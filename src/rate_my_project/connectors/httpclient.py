# Copyright 2023-2026 Christophe Le Douarec
"""Client to communicate with Http."""

import logging
from typing import Self, TypeAlias

from aiohttp import BasicAuth, ClientSession, TCPConnector

#: Create logger for this file.
logger = logging.getLogger()

#: JSON value as decoded from a response body.
JsonValue: TypeAlias = (
    dict[str, "JsonValue"]
    | list["JsonValue"]
    | str
    | int
    | float
    | bool
    | None
)


class HttpClient:
    """This class is used to interfacing Http server."""

    def __init__(
        self,
        http_url: str,
        auth: BasicAuth | None = None,
        headers: dict | None = None,
    ) -> None:
        """Constructs the Http client.

        Args:
            http_url: URL to connect to Http server.
            auth: Authentication to connect to server.
            headers: Headers used for all sessions.

        Raises:
            ValueError: If URL is empty.
        """
        logger.debug("Create Http client")

        if not http_url:
            msg = "Http URL is invalid"
            raise ValueError(msg)
        self._url: str = http_url

        #: Server authentication
        self._auth: BasicAuth | None = auth

        #: Headers for all session
        self._headers: dict | None = headers

        #: HTTP session
        self._session: ClientSession | None = None

        logger.debug("Http client created")

    async def __aenter__(self) -> Self:
        """Create Http session to send multiple requests.

        Returns:
            The client itself, with an open session.
        """
        self._session = ClientSession(
            auth=self._auth,
            headers=self._headers,
            raise_for_status=True,
            connector=TCPConnector(limit=50),
        )
        return self

    async def __aexit__(self, *err: object) -> None:
        """Close Http session."""
        await self._session.close()
        self._session = None

    async def get(
        self,
        suffix_url: str,
        headers: dict,
        query: object = None,
    ) -> JsonValue:
        """Send a GET request.

        Args:
            suffix_url: Last part of the URL contains the request.
            headers: Header for the request.
            query: Query of the request.

        Returns:
            Response.
        """
        if self._session:
            async with self._session.get(
                url=self._url + suffix_url,
                headers=headers,
                params=query,
            ) as response:
                return await response.json()
        else:
            async with (
                ClientSession(
                    auth=self._auth,
                    headers=self._headers,
                    raise_for_status=True,
                    connector=TCPConnector(limit=50),
                ) as session,
                session.get(
                    url=self._url + suffix_url,
                    headers=headers,
                    params=query,
                ) as response,
            ):
                return await response.json()

    async def post(
        self,
        suffix_url: str,
        headers: dict,
        json: JsonValue = None,
        data: object = None,
    ) -> JsonValue:
        """Send a POST request.

        Args:
            suffix_url: Last part of the URL contains the request.
            headers: Header for the request.
            json: JSON payload of the request.
            data: Payload of the request.

        Returns:
            Response.
        """
        if self._session:
            async with self._session.post(
                url=self._url + suffix_url,
                data=data,
                json=json,
                headers=headers,
            ) as response:
                return await response.json()
        else:
            async with (
                ClientSession(
                    auth=self._auth,
                    headers=self._headers,
                    raise_for_status=True,
                    connector=TCPConnector(limit=50),
                ) as session,
                session.post(
                    url=self._url + suffix_url,
                    data=data,
                    json=json,
                    headers=headers,
                ) as response,
            ):
                return await response.json()

    async def put(
        self,
        suffix_url: str,
        headers: dict,
        json: JsonValue = None,
        data: object = None,
    ) -> JsonValue:
        """Send a PUT request.

        Args:
            suffix_url: Last part of the URL contains the request.
            headers: Header for the request.
            json: JSON payload of the request.
            data: Payload of the request.

        Returns:
            Response.
        """
        if self._session:
            async with self._session.put(
                url=self._url + suffix_url,
                data=data,
                json=json,
                headers=headers,
            ) as response:
                return await response.json()
        else:
            async with (
                ClientSession(
                    auth=self._auth,
                    headers=self._headers,
                    raise_for_status=True,
                    connector=TCPConnector(limit=50),
                ) as session,
                session.put(
                    url=self._url + suffix_url,
                    data=data,
                    json=json,
                    headers=headers,
                ) as response,
            ):
                return await response.json()
