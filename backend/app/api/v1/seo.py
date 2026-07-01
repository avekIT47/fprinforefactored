"""SEO-эндпоинты: sitemap.xml и robots.txt (генерируются из БД).

nginx проксирует /sitemap.xml и /robots.txt на эти маршруты.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.models import News, Protocol, Region

router = APIRouter(tags=["seo"])

STATIC_PAGES = [
    ("/", "daily", "1.0"),
    ("/regions", "weekly", "0.9"),
    ("/federations", "weekly", "0.8"),
    ("/calendar", "daily", "0.9"),
    ("/protocols", "weekly", "0.9"),
    ("/documents", "weekly", "0.7"),
    ("/news", "daily", "0.6"),
    ("/about", "monthly", "0.4"),
    ("/contacts", "monthly", "0.4"),
]


@router.get("/sitemap.xml", include_in_schema=False)
async def sitemap(db: AsyncSession = Depends(get_db)) -> Response:
    base = settings.site_base_url.rstrip("/")
    today = datetime.now(UTC).date().isoformat()
    entries: list[str] = []

    def add(path: str, changefreq: str, priority: str, lastmod: str = today) -> None:
        entries.append(
            f"<url><loc>{base}{path}</loc><lastmod>{lastmod}</lastmod>"
            f"<changefreq>{changefreq}</changefreq><priority>{priority}</priority></url>"
        )

    for path, freq, prio in STATIC_PAGES:
        add(path, freq, prio)

    regions = (await db.execute(select(Region))).scalars().all()
    for region in regions:
        add(
            f"/regions/{region.slug}",
            "weekly",
            "0.8" if region.has_data else "0.5",
            region.updated_at.date().isoformat(),
        )

    years = (await db.execute(select(Protocol.year).distinct())).scalars().all()
    for year in sorted(years, reverse=True):
        add(f"/protocols/{year}", "monthly", "0.7")

    news = (
        await db.execute(
            select(News).where(News.is_published.is_(True)).order_by(News.published_at.desc()).limit(500)
        )
    ).scalars().all()
    for item in news:
        add(f"/news/{item.slug}", "monthly", "0.5", item.published_at.date().isoformat())

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>"
    )
    return Response(content=xml, media_type="application/xml")


@router.get("/robots.txt", include_in_schema=False)
async def robots() -> PlainTextResponse:
    base = settings.site_base_url.rstrip("/")
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin\n"
        "Disallow: /api/\n"
        "Disallow: /search\n"
        f"\nSitemap: {base}/sitemap.xml\n"
    )
    return PlainTextResponse(content)
