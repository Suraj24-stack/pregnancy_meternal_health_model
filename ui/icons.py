"""Clean, accessible inline SVG healthcare icons for the Maternal & Family Health AI Assistant."""


def _svg(path_body: str, size: int = 20, color: str = "currentColor", stroke_width: float = 1.9) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round" '
        f'style="display:inline-block;vertical-align:middle;flex-shrink:0;" aria-hidden="true">'
        f'{path_body}</svg>'
    )


def brand_logo(size: int = 38) -> str:
    """Soft maternal heart-and-care emblem."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 44 44" '
        f'fill="none" style="display:inline-block;vertical-align:middle;flex-shrink:0;" aria-hidden="true">'
        '<rect width="44" height="44" rx="14" fill="#FCE7F0"/>'
        '<path d="M22 33.2C22 33.2 11.5 26.7 11.5 18.6C11.5 14.9 14.3 12.2 17.7 12.2C19.8 12.2 21.3 13.3 22 14.7'
        'C22.7 13.3 24.2 12.2 26.3 12.2C29.7 12.2 32.5 14.9 32.5 18.6C32.5 26.7 22 33.2 22 33.2Z" '
        'fill="#F5C2D5" stroke="#C85A82" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M22 18.2V25.2M18.5 21.7H25.5" stroke="#A63D65" stroke-width="2.1" stroke-linecap="round"/>'
        '</svg>'
    )


def icon_heart_pulse(size: int = 20, color: str = "#C85A82") -> str:
    return _svg(
        '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>'
        '<path d="M3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/>',
        size=size,
        color=color,
    )


def icon_stethoscope(size: int = 20, color: str = "#C85A82") -> str:
    return _svg(
        '<path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/>'
        '<path d="M8 15v1a6 6 0 0 0 6 6v0a6 6 0 0 0 6-6v-4"/>'
        '<circle cx="20" cy="10" r="2"/>',
        size=size,
        color=color,
    )


def icon_book(size: int = 20, color: str = "#7C5CBF") -> str:
    return _svg(
        '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/>',
        size=size,
        color=color,
    )


def icon_shield_alert(size: int = 20, color: str = "#DC2626") -> str:
    return _svg(
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/>'
        '<path d="M12 8v4"/>'
        '<path d="M12 16h.01"/>',
        size=size,
        color=color,
    )


def icon_check_circle(size: int = 18, color: str = "#15803D") -> str:
    return _svg(
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="m9 12 2 2 4-4"/>',
        size=size,
        color=color,
    )


def icon_alert_triangle(size: int = 18, color: str = "#B45309") -> str:
    return _svg(
        '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/>'
        '<path d="M12 9v4"/>'
        '<path d="M12 17h.01"/>',
        size=size,
        color=color,
    )


def icon_alert_octagon(size: int = 18, color: str = "#B91C1C") -> str:
    return _svg(
        '<polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/>'
        '<line x1="12" x2="12" y1="8" y2="12"/>'
        '<line x1="12" x2="12.01" y1="16" y2="16"/>',
        size=size,
        color=color,
    )


def icon_info(size: int = 16, color: str = "#64748B") -> str:
    return _svg(
        '<circle cx="12" cy="12" r="10"/>'
        '<path d="M12 16v-4"/>'
        '<path d="M12 8h.01"/>',
        size=size,
        color=color,
    )


def icon_external_link(size: int = 14, color: str = "#A63D65") -> str:
    return _svg(
        '<path d="M15 3h6v6"/>'
        '<path d="M10 14 21 3"/>'
        '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
        size=size,
        color=color,
    )
