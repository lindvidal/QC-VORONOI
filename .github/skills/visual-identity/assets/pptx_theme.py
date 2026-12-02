"""PowerPoint (python-pptx) theme constants for the visual-identity skill."""

from pptx.dml.color import RGBColor


class Palette:
    """Editorial Científico & Tecnológico color palette."""

    # Light Mode
    PRIMARY = RGBColor(0x0F, 0x17, 0x2A)       # #0F172A Deep Slate
    PRIMARY_SOFT = RGBColor(0x1E, 0x29, 0x3B)  # #1E293B Slate 800
    SECONDARY = RGBColor(0xC2, 0x41, 0x0C)     # #C2410C Terracotta
    SECONDARY_SOFT = RGBColor(0xD9, 0x77, 0x06)  # #D97706 Warm Amber
    TERTIARY = RGBColor(0x0F, 0x76, 0x6E)      # #0F766E Deep Teal

    BG_LIGHT = RGBColor(0xFA, 0xF9, 0xF6)      # #FAF9F6 Off-white paper
    SURFACE_LIGHT = RGBColor(0xFF, 0xFF, 0xFF)  # #FFFFFF White
    TEXT_LIGHT = RGBColor(0x0F, 0x17, 0x2A)    # #0F172A
    MUTED_LIGHT = RGBColor(0x47, 0x55, 0x69)   # #475569
    BORDER_LIGHT = RGBColor(0xE2, 0xE8, 0xF0)  # #E2E8F0

    # Dark Mode
    BG_DARK = RGBColor(0x0B, 0x11, 0x20)       # #0B1120 Midnight Slate
    SURFACE_DARK = RGBColor(0x1E, 0x29, 0x3B)  # #1E293B
    TEXT_DARK = RGBColor(0xF1, 0xF5, 0xF9)     # #F1F5F9
    MUTED_DARK = RGBColor(0x94, 0xA3, 0xB8)    # #94A3B8
    SECONDARY_DARK = RGBColor(0xFB, 0x92, 0x3C)  # #FB923C
    TERTIARY_DARK = RGBColor(0x2D, 0xD4, 0xBF)   # #2DD4BF


class Fonts:
    """Typography hierarchy with safe Windows/Office fallbacks."""

    DISPLAY = "Fraunces"
    DISPLAY_FALLBACK = "Georgia"
    BODY = "Geist"
    BODY_FALLBACK = "Segoe UI"
    MONO = "Geist Mono"
    MONO_FALLBACK = "Consolas"
