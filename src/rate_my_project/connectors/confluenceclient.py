# Copyright 2023-2026 Christophe Le Douarec
"""Client to communicate with Confluence."""

import asyncio
import logging
import pathlib
from typing import ClassVar, Self

from aiohttp import BasicAuth

from .httpclient import HttpClient

#: Create logger for this file.
logger = logging.getLogger()


class ConfluenceClient:
    """This class is used to interfacing Confluence server."""

    #: Standard headers
    STANDARD_HEADERS: ClassVar[dict[str, str]] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    #: No check headers
    NO_CHECK_HEADERS: ClassVar[dict[str, str]] = {
        "X-Atlassian-Token": "no-check",
    }

    def __init__(
        self,
        confluence_url: str,
        confluence_username: str,
        confluence_password: str,
    ) -> None:
        """Constructs the Confluence client.

        Args:
            confluence_url: URL to connect to Confluence.
            confluence_username: Username to connect to Confluence.
            confluence_password: Password to connect to Confluence.

        Raises:
            ValueError: If URL, username or password are invalids.
        """
        logger.debug("Create Confluence client")

        if not confluence_url:
            msg = "Confluence URL is invalid"
            raise ValueError(msg)
        if not confluence_username:
            msg = "Confluence username is invalid"
            raise ValueError(msg)
        if not confluence_password:
            msg = "Confluence password is invalid"
            raise ValueError(msg)

        self._http_client: HttpClient = HttpClient(
            confluence_url.rstrip("/") + "/wiki/rest/api/",
            BasicAuth(confluence_username, confluence_password),
        )

        logger.debug("Confluence client created")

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

    async def get_page_content(self, space: str, title: str) -> dict:
        """Get a page content from `title` in the `space`.

        Args:
            space: Confluence space.
            title: Page title.

        Returns:
            Content if page is found.

        Raises:
            ValueError: If the page is not found.
        """
        query = {
            "spaceKey": space,
            "title": title,
        }
        response = await self._http_client.get(
            "content",
            self.STANDARD_HEADERS,
            query,
        )
        if not response["results"]:
            msg = "Page not found"
            raise ValueError(msg)
        return response["results"][0]

    async def get_page_content_id(self, space: str, title: str) -> int:
        """Get a page content identifier from `title` in the `space`.

        Args:
            space: Confluence space.
            title: Page title.

        Returns:
            Identifier of the page.
        """
        response = await self.get_page_content(space, title)
        return response["id"]

    async def get_page_content_version(self, space: str, title: str) -> int:
        """Get a page content version from `title` in the `space`.

        Args:
            space: Confluence space.
            title: Page title.

        Returns:
            Version of the page.
        """
        page_id = await self.get_page_content_id(space, title)
        response = await self._http_client.get(
            f"content/{page_id}/history",
            self.STANDARD_HEADERS,
        )
        return response["lastUpdated"]["number"]

    async def create_or_update_page(
        self,
        space: str,
        parent_page: str,
        title: str,
        message: str,
        representation: str = "wiki",
    ) -> None:
        """Create or update page in Confluence in the given `space`.

        The page will be located under the `parent_page` and will have the
        given `title` and content `message` in given `representation` format.
        By default, Wiki markup format is used but "storage" can also be used.

        Args:
            space: Confluence space.
            parent_page: Name of the parent page.
            title: Page title.
            message: Page message.
            representation: Content format (wiki or storage).

        Raises:
            ValueError: If parent page is not found or if `representation` is
                not supported.
        """
        logger.debug("Create or update page")

        if representation not in {"storage", "wiki"}:
            msg = "Wrong value for representation"
            raise ValueError(msg)

        parent_id = await self.get_page_content_id(space, parent_page)

        query = {
            "type": "page",
            "title": title,
            "space": {"key": space},
            "ancestors": [{"id": parent_id}],
            "body": {
                representation: {
                    "value": message,
                    "representation": representation,
                },
            },
        }

        update = False
        try:
            page_id = await self.get_page_content_id(space, title)
            query["id"] = str(page_id)
            update = True
        except Exception:  # ruff: ignore[catch-exception-or-base-exception]
            # Any failure to find the page means that it must be created.
            logger.debug("Page %s not found, it will be created", title)

        if update:
            version = await self.get_page_content_version(space, title)
            query["version"] = {"number": version + 1}
            await self._http_client.put(
                f"content/{query['id']}",
                self.STANDARD_HEADERS,
                query,
            )
            logger.debug("Page updated")
        else:
            await self._http_client.post(
                "content",
                self.STANDARD_HEADERS,
                query,
            )
            logger.debug("New page created")

    async def upload_files(
        self,
        space: str,
        title: str,
        filenames: list[str],
    ) -> None:
        """Upload files and attach them to the page `title` in the `space`.

        Args:
            space: Confluence space.
            title: Page title.
            filenames: List of file to upload.
        """
        page_id = await self.get_page_content_id(space, title)
        for filename in filenames:
            file = await asyncio.to_thread(pathlib.Path(filename).open, "rb")
            with file:
                query = {
                    "type": "attachment",
                    "minorEdit": "true",
                    "file": file,
                }

                await self._http_client.put(
                    f"content/{page_id}/child/attachment",
                    self.NO_CHECK_HEADERS,
                    data=query,
                )
