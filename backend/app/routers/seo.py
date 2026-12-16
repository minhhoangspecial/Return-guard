"""SEO HTML routes, store policy guide routes, robots.txt, and sitemap.xml."""
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from app.services import seo_service

router = APIRouter(include_in_schema=False)


def _make_seo_page_handler(path: str):
    def serve_page():
        html = seo_service.render_seo_html(path)
        return HTMLResponse(html, headers={"Cache-Control": "no-cache"})

    return serve_page


for _route_path in seo_service.SEO_PAGES:
    router.add_api_route(_route_path, _make_seo_page_handler(_route_path), methods=["GET"])


@router.get("/stores/{slug}")
def store_guide_page(slug: str):
    html = seo_service.render_store_seo_html(slug)
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@router.get("/robots.txt")
def robots_txt():
    return PlainTextResponse(seo_service.build_robots_txt())


@router.get("/sitemap.xml")
def sitemap_xml():
    return Response(seo_service.build_sitemap_xml(), media_type="application/xml")
