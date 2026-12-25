from app.modules.analytics.report_generator import (
    sanitize_pdf_text,
    _build_pdf_bytes,
)


def test_pdf_text_sanitization():
    assert sanitize_pdf_text("<b>Hello</b>") == (
        "&lt;b&gt;Hello&lt;/b&gt;"
    )


def test_pdf_ampersand_sanitization():
    assert sanitize_pdf_text("Marketing & Sales") == (
        "Marketing &amp; Sales"
    )


def test_pdf_image_markup_is_not_processed():
    snapshot = {
        "report_name": '<img src="nonexistent.png"/>',
        "organization_name": "Test Organization",
        "date_from": "2026-12-01",
        "date_to": "2026-12-25",
        "timezone": "UTC",
    }

    result = _build_pdf_bytes(snapshot)

    assert result.startswith(b"%PDF-")