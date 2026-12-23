# Copyright 2023-2026 Christophe Le Douarec
"""Client to communicate with Jira."""

import asyncio
import logging
from typing import ClassVar, Self

from aiohttp import BasicAuth

from .httpclient import HttpClient

#: Create logger for this file.
logger = logging.getLogger()


class JiraClient:
    """This class is used to interfacing Jira server."""

    #: Version of Atlassian API used
    API_VERSION: int = 3

    #: Standard headers
    STANDARD_HEADERS: ClassVar[dict[str, str]] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    def __init__(
        self,
        jira_url: str,
        jira_username: str,
        jira_password: str,
    ) -> None:
        """Constructs the Jira client.

        Args:
            jira_url: URL to connect to Jira.
            jira_username: Username to connect to Jira.
            jira_password: Password to connect to Jira.

        Raises:
            ValueError: If Jira credentials or URL are empty.
        """
        logger.debug("Create Jira client")

        if not jira_url:
            msg = "Jira URL is invalid"
            raise ValueError(msg)
        if not jira_username:
            msg = "Jira username is invalid"
            raise ValueError(msg)
        if not jira_password:
            msg = "Jira password is invalid"
            raise ValueError(msg)

        self._http_client: HttpClient = HttpClient(
            jira_url.rstrip("/") + f"/rest/api/{self.API_VERSION}/",
            BasicAuth(jira_username, jira_password),
        )

        logger.debug("Jira client created")

    async def __aenter__(self) -> Self:
        """Create session to send requests.

        Returns:
            The client itself, with an open session.
        """
        await self._http_client.__aenter__()
        return self

    async def __aexit__(self, *err: object) -> None:
        """Close session."""
        await self._http_client.__aexit__(*err)

    async def _get_paginated(
        self,
        suffix_url: str,
        headers: dict,
        query: dict,
        result_field: str,
    ) -> list:
        """Send a GET request and aggregated the response.

        Args:
            suffix_url: Last part of the URL contains the request.
            headers: Header for the request.
            query: Query of the request.
            result_field: Field of the response holding the results.

        Returns:
            Response.
        """
        responses = []
        while True:
            response = await self._http_client.get(suffix_url, headers, query)
            responses += response[result_field]

            if query["startAt"] + query["maxResults"] >= response["total"]:
                break
            query["startAt"] += query["maxResults"]

        return responses

    async def ticket(
        self,
        key: str,
        fields: list[str] | str | None = None,
    ) -> dict:
        """Get ticket information from a given `key`.

        Args:
            key: Key of the ticket.
            fields: list of fields, for example: ['priority', 'summary']

        Returns:
            Ticket information.
        """
        if fields is None:
            fields = "*all"

        query = {
            "fields": fields,
        }
        return await self._http_client.get(
            f"issue/{key}",
            self.STANDARD_HEADERS,
            query,
        )

    async def validate_jql(self, jql: str) -> None:
        """Validate `jql` request.

        Args:
            jql: JQL request to validate.

        Raises:
            ValueError: If the JQL request is invalid.
        """
        query = {"queries": [jql]}
        response = await self._http_client.post(
            "jql/parse",
            self.STANDARD_HEADERS,
            query,
        )
        if "errors" in response["queries"][0]:
            raise ValueError(response["queries"][0]["errors"][0])

    async def tickets_from_jql(
        self,
        jql: str,
        fields: list[str] | str | None = None,
    ) -> list:
        """Get tickets from a `jql` request.

        Args:
            jql: JQL request to find tickets.
            fields: list of fields, for example: ['priority', 'summary']

        Returns:
            Tickets list found.
        """
        if fields is None:
            fields = "*all"

        query = {
            "jql": jql,
            "fields": fields,
            "startAt": 0,
            "maxResults": 100,
        }
        return await self._get_paginated(
            "search",
            self.STANDARD_HEADERS,
            query,
            "issues",
        )

    async def changelogs(self, key: str) -> list:
        """Get all changelogs of a given ticket.

        Args:
            key: Key of the ticket.

        Returns:
            Changelogs list.
        """
        query = {
            "startAt": 0,
            "maxResults": 100,
        }
        return await self._get_paginated(
            f"issue/{key}/changelog",
            self.STANDARD_HEADERS,
            query,
            "values",
        )

    async def changelogs_from_tickets(self, tickets: list) -> list:
        """Get changelogs information from a list of `tickets`.

        Args:
            tickets: List of tickets.

        Returns:
            List of changelogs information.
        """
        tasks = []
        for ticket in tickets:
            task = asyncio.create_task(self.changelogs(ticket["key"]))
            tasks.append(task)

        return await asyncio.gather(*tasks)

    async def parents_from_tickets(self, tickets: list) -> list:
        """Get parents information from a list of `tickets`.

        Args:
            tickets: List of tickets.

        Returns:
            List of parents information.
        """
        tasks = []
        for ticket in tickets:
            if ticket["fields"].get("parent"):
                task = asyncio.create_task(
                    self.ticket(ticket["fields"]["parent"]["key"]),
                )
                tasks.append(task)

        return await asyncio.gather(*tasks)

    async def versions(self, key: str) -> list:
        """Get all versions of a given project ordered by ranking.

        Args:
            key: Key of the project.

        Returns:
            Versions list.
        """
        query = {"startAt": 0, "maxResults": 100, "orderBy": "-sequence"}
        return await self._get_paginated(
            f"project/{key}/version",
            self.STANDARD_HEADERS,
            query,
            "values",
        )

    async def fields_information(self) -> list:
        """Get all fields information like id and associated display name.

        Returns:
            List of fields information.
        """
        return await self._http_client.get("field", self.STANDARD_HEADERS)
