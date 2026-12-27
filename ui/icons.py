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
    """Soft maternal heart-and-care emblem in Soft Blush and Rose Pink."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 44 44" '
        f'fill="none" style="display:inline-block;vertical-align:middle;flex-shrink:0;" aria-hidden="true">'
        '<rect width="44" height="44" rx="13" fill="#F5DCE7"/>'
        '<path d="M22 32.5C22 32.5 12 26.3 12 18.8C12 15.4 14.6 12.8 17.8 12.8C19.8 12.8 21.3 13.8 22 15.2'
        'C22.7 13.8 24.2 12.8 26.2 12.8C29.4 12.8 32 15.4 32 18.8C32 26.3 22 32.5 22 32.5Z" '
        'fill="none" stroke="#AE547C" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M22 18.5V24.5M19 21.5H25" stroke="#AE547C" stroke-width="2.1" stroke-linecap="round"/>'
        '</svg>'
    )


def icon_heart_pulse(size: int = 20, color: str = "#AE547C") -> str:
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


def icon_pregnancy_ai_avatar(size: int = 38) -> str:
    """Soft rose rounded badge with a maternal heart-and-baby care emblem for the AI assistant."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 40 40" '
        f'fill="none" style="display:inline-block;vertical-align:middle;flex-shrink:0;" aria-hidden="true">'
        '<defs>'
        '<linearGradient id="maternalAiBadgeGrad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#FCE7F0"/>'
        '<stop offset="100%" stop-color="#F8D4E4"/>'
        '</linearGradient>'
        '</defs>'
        '<rect x="0.75" y="0.75" width="38.5" height="38.5" rx="11.5" '
        'fill="url(#maternalAiBadgeGrad)" stroke="#F0BED3" stroke-width="1.5"/>'
        '<path d="M20 31C20 31 9.6 24.4 9.6 16.8C9.6 13.3 12.4 10.8 15.6 10.8C17.6 10.8 19.2 11.9 20 13.3'
        'C20.8 11.9 22.4 10.8 24.4 10.8C27.6 10.8 30.4 13.3 30.4 16.8C30.4 24.4 20 31 20 31Z" '
        'fill="#FFF7FA" stroke="#C85A82" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="20" cy="17.5" r="2.35" fill="#A63D65"/>'
        '<path d="M15.3 21.8C16.7 24.8 23.3 24.8 24.7 21.8C23.2 20.9 21.6 20.5 20 20.5C18.4 20.5 16.8 20.9 15.3 21.8Z" '
        'fill="#C85A82" stroke="#A63D65" stroke-width="1.25" stroke-linejoin="round"/>'
        '<path d="M32.4 5.8L33.05 7.55L34.8 8.2L33.05 8.85L32.4 10.6L31.75 8.85L30 8.2L31.75 7.55Z" '
        'fill="#A63D65"/>'
        '</svg>'
    )


def icon_maternal_user_avatar(size: int = 38) -> str:
    """Soft lavender-blush rounded badge with a minimal expectant-mother silhouette."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 40 40" '
        f'fill="none" style="display:inline-block;vertical-align:middle;flex-shrink:0;" aria-hidden="true">'
        '<rect x="0.75" y="0.75" width="38.5" height="38.5" rx="11.5" '
        'fill="#F5F1FE" stroke="#E3D9FB" stroke-width="1.5"/>'
        '<circle cx="21.4" cy="12.1" r="4" fill="#7C5CBF"/>'
        '<circle cx="25.5" cy="11.4" r="1.75" fill="#7C5CBF"/>'
        '<path d="M17.8 18.2C19.4 17 23.1 17 24.5 18.5C25.9 20 26.2 26.4 25.5 32.3C25.4 33 24.8 33.5 24.1 33.5'
        'H16.2C15.4 33.5 14.8 32.8 14.8 32C14.8 30.2 13.2 28 13.2 25.2C13.2 22.5 15.1 21 16 19.8'
        'C16.5 19 17 18.6 17.8 18.2Z" fill="#7C5CBF"/>'
        '<path d="M21.2 21.6C21.1 24.4 19.2 26.7 16.3 26.8" '
        'stroke="#F5F1FE" stroke-width="1.45" stroke-linecap="round"/>'
        '</svg>'
    )


def icon_pregnancy_care(size: int = 20, color: str = "#C85A82") -> str:
    """Clean heart-with-cross maternal care icon."""
    return _svg(
        '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>'
        '<path d="M12 8.5v5"/>'
        '<path d="M9.5 11h5"/>',
        size=size,
        color=color,
    )


def icon_nutrition(size: int = 20, color: str = "#15803D") -> str:
    """Clean botanical leaf icon for maternal nutrition."""
    return _svg(
        '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/>'
        '<path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
        size=size,
        color=color,
    )


def icon_fetal_health(size: int = 20, color: str = "#7C5CBF") -> str:
    """Clean fetal wellness & monitoring icon."""
    return _svg(
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M7.5 12.5h2.2l1.3-3 2 5 1.3-2h2.2"/>',
        size=size,
        color=color,
    )


def icon_labor_delivery(size: int = 20, color: str = "#B45309") -> str:
    """Clean clinical clock icon for labor timing and delivery readiness."""
    return _svg(
        '<circle cx="12" cy="12" r="9"/>'
        '<polyline points="12 7 12 12 15.5 13.5"/>',
        size=size,
        color=color,
    )


def icon_postpartum(size: int = 20, color: str = "#A63D65") -> str:
    """Clean gentle recovery & mental wellness emblem for postpartum care."""
    return _svg(
        '<path d="M12 22c4-2.5 7-6.2 7-10.5A7 7 0 0 0 5 11.5C5 15.8 8 19.5 12 22Z"/>'
        '<circle cx="12" cy="10.5" r="2.2"/>',
        size=size,
        color=color,
    )


def icon_breastfeeding(size: int = 20, color: str = "#0F766E") -> str:
    """Clean nourishment droplet icon for breastfeeding guidance."""
    return _svg(
        '<path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/>'
        '<path d="M9.5 14.5a3 3 0 0 0 3 2.5"/>',
        size=size,
        color=color,
    )


def icon_search(size: int = 16, color: str = "#64748B") -> str:
    """Clean magnifying glass icon."""
    return _svg(
        '<circle cx="11" cy="11" r="7"/>'
        '<path d="m20 20-3.5-3.5"/>',
        size=size,
        color=color,
    )


def icon_blood_pressure(size: int = 20, color: str = "#A63D65") -> str:
    """Clean blood pressure / cardiovascular pulse gauge icon."""
    return _svg(
        '<path d="M12 21a9 9 0 1 1 9-9"/>'
        '<path d="M12 7v5l3 2"/>'
        '<path d="M16 19h6"/>'
        '<path d="M19 16v6"/>',
        size=size,
        color=color,
    )


def icon_neuro_vision(size: int = 20, color: str = "#A63D65") -> str:
    """Clean eye / neurological vision warning icon."""
    return _svg(
        '<path d="M2 12s3.5-6.5 10-6.5S22 12 22 12s-3.5 6.5-10 6.5S2 12 2 12Z"/>'
        '<circle cx="12" cy="12" r="3"/>',
        size=size,
        color=color,
    )


def icon_bleeding_alert(size: int = 20, color: str = "#A63D65") -> str:
    """Clean clinical droplet alert icon for bleeding or fluid leakage."""
    return _svg(
        '<path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z"/>'
        '<path d="M12 10v4"/>'
        '<path d="M12 17h.01"/>',
        size=size,
        color=color,
    )


def icon_respiratory_pain(size: int = 20, color: str = "#A63D65") -> str:
    """Clean respiratory / chest & abdominal discomfort icon."""
    return _svg(
        '<path d="M12 3v9"/>'
        '<path d="M12 9c-1.5 0-3 .8-4.2 2.2C6.4 12.8 5.5 15.2 5.5 18a2.5 2.5 0 0 0 2.5 2.5h1.5a1.5 1.5 0 0 0 1.5-1.5v-5.5"/>'
        '<path d="M12 9c1.5 0 3 .8 4.2 2.2 1.4 1.6 2.3 4 2.3 6.8a2.5 2.5 0 0 1-2.5 2.5h-1.5a1.5 1.5 0 0 1-1.5-1.5v-5.5"/>',
        size=size,
        color=color,
    )


def icon_urgent_crisis(size: int = 20, color: str = "#A63D65") -> str:
    """Clean medical emergency cross inside rounded shield/frame for crisis or high fever."""
    return _svg(
        '<rect x="3" y="3" width="18" height="18" rx="4"/>'
        '<path d="M12 8v8"/>'
        '<path d="M8 12h8"/>',
        size=size,
        color=color,
    )


def icon_arrow_right(size: int = 14, color: str = "#B91C1C") -> str:
    """Compact directional arrow for recommended action callouts."""
    return _svg(
        '<path d="M5 12h14"/>'
        '<path d="m13 6 6 6-6 6"/>',
        size=size,
        color=color,
        stroke_width=2.2,
    )


def icon_leaf(size: int = 18, color: str = "#2E5A36") -> str:
    """Gentle botanical leaf icon for wellness and pregnancy stage indicators."""
    return _svg(
        '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/>'
        '<path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
        size=size,
        color=color,
    )


def icon_clock(size: int = 14, color: str = "#76676F") -> str:
    """Subtle clock icon for recent consultations."""
    return _svg(
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M12 7v5l3 2"/>',
        size=size,
        color=color,
    )


def icon_heart_outline(size: int = 16, color: str = "#AE547C") -> str:
    """Warm outline heart icon."""
    return _svg(
        '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
        size=size,
        color=color,
    )


def icon_sparkles(size: int = 16, color: str = "#AE547C") -> str:
    """Gentle sparkle icon for AI assistant."""
    return _svg(
        '<path d="m12 3-1.9 5.8a2 2 0 0 1-1.3 1.3L3 12l5.8 1.9a2 2 0 0 1 1.3 1.3L12 21l1.9-5.8a2 2 0 0 1 1.3-1.3L21 12l-5.8-1.9a2 2 0 0 1-1.3-1.3Z"/>',
        size=size,
        color=color,
    )


def illustration_maternal_hero(width: int = 152) -> str:
    """Warm, comforting maternal illustration for the welcome hero card."""
    height = int(round(width * 1.05))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 180 190" fill="none" aria-hidden="true" '
        f'style="display:block;flex-shrink:0;">'
        # Soft blush halo circle
        '<circle cx="96" cy="96" r="74" fill="#F5DCE7" fill-opacity="0.72"/>'
        '<circle cx="96" cy="96" r="56" fill="#F1E7F7" fill-opacity="0.55"/>'
        # Botanical sage green sprig on the left
        '<path d="M36 144C34 124 38 106 47 92" stroke="#6B9E78" stroke-width="3.2" stroke-linecap="round"/>'
        '<path d="M38 118C28 112 24 103 28 96C34 99 39 107 38 118Z" fill="#A9CCA3" fill-opacity="0.85"/>'
        '<path d="M41 104C49 98 56 97 59 103C54 108 46 109 41 104Z" fill="#8AB884" fill-opacity="0.85"/>'
        # Floating Rose Pink heart
        '<path d="M144 46C144 46 135 40.5 135 34.2C135 31.2 137.3 29 140.1 29C141.9 29 143.3 29.9 144 31.2'
        'C144.7 29.9 146.1 29 147.9 29C150.7 29 153 31.2 153 34.2C153 40.5 144 46 144 46Z" '
        'fill="#AE547C"/>'
        # Mother hair back
        '<path d="M72 54C72 34 86 22 102 22C118 22 131 35 131 54V82C131 86 127 89 123 89H80C76 89 72 86 72 82V54Z" '
        'fill="#5C3D4A"/>'
        # Neck & face
        '<rect x="94" y="68" width="14" height="16" rx="6" fill="#D9A78B"/>'
        '<ellipse cx="101" cy="54" rx="18" ry="21" fill="#E6B89C"/>'
        # Hair front wave
        '<path d="M82 48C84 32 95 25 106 27C117 29 122 39 120 50C114 43 105 40 94 42C89 43 85 45 82 48Z" '
        'fill="#5C3D4A"/>'
        # Dress & pregnant silhouette
        '<path d="M77 86C77 80 86 77 101 77C116 77 125 81 128 92C132 108 142 122 140 142C139 153 132 162 124 166H70'
        'C67 148 70 112 77 86Z" fill="#A674A8"/>'
        # Soft bump highlight
        '<circle cx="114" cy="134" r="24" fill="#C49AC5" fill-opacity="0.65"/>'
        # Gentle arm & hand cradling bump
        '<path d="M84 95C82 114 89 130 109 135C116 137 122 135 124 131" '
        'stroke="#E6B89C" stroke-width="9" stroke-linecap="round"/>'
        '<path d="M120 100C125 111 127 121 123 129" '
        'stroke="#D9A78B" stroke-width="7.5" stroke-linecap="round"/>'
        '</svg>'
    )
