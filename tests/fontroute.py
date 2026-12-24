"""Serve the app's Google Fonts from tests/fonts/ so layout checks measure the real typefaces offline.
usage: from fontroute import route_fonts; await route_fonts(page)"""
import os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
with open(os.path.join(D, 'local.css'), encoding='utf8') as _f:
    CSS = _f.read()


async def route_fonts(page):
    async def h(route):
        url = route.request.url
        if 'fonts.googleapis.com' in url:
            await route.fulfill(status=200, content_type='text/css', body=CSS)
        elif 'fonts.local/' in url:
            p = os.path.join(D, url.split('fonts.local/')[1])
            if os.path.exists(p):
                with open(p, 'rb') as f:
                    await route.fulfill(status=200, content_type='font/woff2', body=f.read())
            else:
                await route.abort()
        else:
            await route.abort()

    await page.route('**/fonts.googleapis.com/**', h)
    await page.route('**/fonts.gstatic.com/**', lambda r: r.abort())
    await page.route('http://fonts.local/**', h)
