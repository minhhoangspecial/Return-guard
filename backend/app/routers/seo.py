"""SEO HTML routes, store policy guide routes, robots.txt, sitemap.xml, and llms.txt."""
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
    router.add_api_route(_route_path, _make_seo_page_handler(_route_path), methods=["GET", "HEAD"])


@router.api_route("/stores/{slug}", methods=["GET", "HEAD"])
def store_guide_page(slug: str):
    html = seo_service.render_store_seo_html(slug)
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@router.api_route("/robots.txt", methods=["GET", "HEAD"])
def robots_txt():
    return PlainTextResponse(seo_service.build_robots_txt(), headers={"Cache-Control": "public, max-age=3600"})


@router.api_route("/sitemap.xml", methods=["GET", "HEAD"])
def sitemap_xml():
    return Response(
        seo_service.build_sitemap_xml(),
        media_type="application/xml",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.api_route("/llms.txt", methods=["GET", "HEAD"])
def llms_txt():
    return PlainTextResponse(seo_service.build_llms_txt(), headers={"Cache-Control": "public, max-age=3600"})
