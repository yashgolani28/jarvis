from pydantic import BaseModel, Field
from core.tool_registry import registry
from services.browser_service import browser_service

class UrlArgs(BaseModel):
    url: str = Field(..., description="The URL to navigate to.")

class SearchArgs(BaseModel):
    query: str = Field(..., description="The search query for Google.")

@registry.register(
    name="open_url",
    description="Open a specific URL in the automated Chrome browser.",
    parameters=UrlArgs
)
async def open_url(args: UrlArgs):
    try:
        await browser_service.navigate(args.url)
        return {"status": "success", "url": args.url}
    except Exception as e:
        return {"error": str(e)}

@registry.register(
    name="search_web",
    description="Search the web using Google in the automated Chrome browser (Headed).",
    parameters=SearchArgs
)
async def search_web(args: SearchArgs):
    try:
        search_url = f"https://www.google.com/search?q={args.query}"
        await browser_service.navigate(search_url)
        # Give a small snippet of what's on the page
        text = await browser_service.get_page_text()
        return {
            "status": "success", 
            "query": args.query, 
            "page_preview": text[:500],
            "note": "Browser is open and visible. You can see the full results there."
        }
    except Exception as e:
        return {"error": str(e)}

@registry.register(
    name="search_web_fast",
    description="Perform a fast text-based search (DuckDuckGo) and return results directly in chat.",
    parameters=SearchArgs
)
async def search_web_fast(args: SearchArgs):
    try:
        results = await browser_service.search_fast(args.query)
        if not results:
            return {"status": "no_results", "message": "No results found for your query."}
        return {"status": "success", "results": results}
    except Exception as e:
        return {"error": str(e)}

class ClickArgs(BaseModel):
    selector: str = Field(..., description="The CSS selector of the element to click.")

@registry.register(
    name="browser_click",
    description="Click an element in the browser using a CSS selector.",
    parameters=ClickArgs,
    require_approval=True
)
async def browser_click(args: ClickArgs):
    try:
        await browser_service.click_element(args.selector)
        return {"status": "success", "clicked": args.selector}
    except Exception as e:
        return {"error": str(e)}

class TypeArgs(BaseModel):
    selector: str = Field(..., description="The CSS selector of the input field.")
    text: str = Field(..., description="The text to type.")

@registry.register(
    name="browser_type",
    description="Type text into a browser input field.",
    parameters=TypeArgs,
    require_approval=True
)
async def browser_type(args: TypeArgs):
    try:
        await browser_service.fill_element(args.selector, args.text)
        return {"status": "success", "typed": args.text, "into": args.selector}
    except Exception as e:
        return {"error": str(e)}

class ScreenshotArgs(BaseModel):
    name: str = Field("screenshot.png", description="The filename for the screenshot.")

@registry.register(
    name="browser_screenshot",
    description="Take a screenshot of the current browser page.",
    parameters=ScreenshotArgs,
    require_approval=True
)
async def browser_screenshot(args: ScreenshotArgs):
    try:
        path = await browser_service.take_screenshot(args.name)
        return {"status": "success", "path": path}
    except Exception as e:
        return {"error": str(e)}

class NoArgs(BaseModel):
    pass

@registry.register(
    name="summarize_current_page",
    description="Read the visible text content of the current browser page.",
    parameters=NoArgs
)
async def summarize_current_page(args: NoArgs):
    try:
        text = await browser_service.get_page_text()
        return {"content_preview": text[:2000], "full_length": len(text)}
    except Exception as e:
        return {"error": str(e)}
