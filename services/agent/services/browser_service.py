from playwright.async_api import async_playwright, BrowserContext, Page
from typing import Optional
from core.config import settings
import os
import httpx
from bs4 import BeautifulSoup
from typing import List, Dict

class BrowserService:
    def __init__(self):
        self.pw = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    async def start(self):
        if not self.pw:
            self.pw = await async_playwright().start()
            
            user_data_dir = os.path.abspath(settings.BROWSER_USER_DATA_DIR)
            os.makedirs(user_data_dir, exist_ok=True)
            
            self.context = await self.pw.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                headless=settings.BROWSER_HEADLESS,
                executable_path=settings.CHROME_PATH,
                args=["--disable-blink-features=AutomationControlled"]
            )
            
            self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()

    async def stop(self):
        if self.context:
            await self.context.close()
        if self.pw:
            await self.pw.stop()

    async def navigate(self, url: str):
        await self.start()
        await self.page.goto(url)

    async def get_page_content(self) -> str:
        if not self.page:
            return ""
        return await self.page.content()

    async def get_page_text(self) -> str:
        if not self.page:
            return ""
        return await self.page.evaluate("() => document.body.innerText")

    async def click_element(self, selector: str):
        await self.start()
        await self.page.click(selector)

    async def fill_element(self, selector: str, text: str):
        await self.start()
        await self.page.fill(selector, text)

    async def take_screenshot(self, name: str = "screenshot.png") -> str:
        await self.start()
        path = os.path.join(settings.BROWSER_USER_DATA_DIR, name)
        await self.page.screenshot(path=path)
        return path

    async def search_fast(self, query: str) -> List[Dict[str, str]]:
        """Perform a fast HTML-only search using DuckDuckGo."""
        url = f"https://html.duckduckgo.com/html/?q={query}"
        headers = {"User-Agent": "Mozilla/5.0"}
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            if response.status_code != 200:
                raise Exception(f"Search failed with status {response.status_code}")
            
            soup = BeautifulSoup(response.text, "html.parser")
            results = []
            for result in soup.select(".result")[:5]:
                title_tag = result.select_one(".result__title")
                snippet_tag = result.select_one(".result__snippet")
                if title_tag and snippet_tag:
                    results.append({
                        "title": title_tag.get_text(strip=True),
                        "snippet": snippet_tag.get_text(strip=True),
                        "url": title_tag.find("a")["href"] if title_tag.find("a") else ""
                    })
            return results

browser_service = BrowserService()
