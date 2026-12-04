import json, re, shutil, sys, pathlib
from PIL import Image, ImageDraw, ImageFont

TEMPLATE = pathlib.Path(r"D:\Clothing_Template")
CLIENTS  = pathlib.Path(r"D:\Clients")

# Theme presets: primary and accent colors
THEMES = {
    "classic": {
        "primary": "#0F3B3A",
        "accent": "#C9A24B",
    },
    "noir": {
        "primary": "#111111",
        "accent": "#B8B2A7",
    },
    "navy": {
        "primary": "#0E1B2E",
        "accent": "#C9A24B",
    },
    "maroon": {
        "primary": "#4A0E17",
        "accent": "#D4AF37",
    },
    "olive": {
        "primary": "#2D3B2D",
        "accent": "#C9A24B",
    },
    "rose": {
        "primary": "#3D1C24",
        "accent": "#D4A373",
    },
}

# dummy string in template -> key in client.json "fields". ORDER MATTERS (longest first).
DUMMY = {
    "https://maps.google.com/?q=123+Main+Street+Your+City": "MAP_URL",
    "123 Main Street, Your City, Your State 000000": "ADDRESS",
    "hello@yourbrand.com": "EMAIL",
    "https://instagram.com/yourbrand": "INSTAGRAM_URL",
    "@yourbrand": "INSTAGRAM_HANDLE",
    "+91 90000 00000": "PHONE_DISPLAY",
    "+919000000000": "PHONE_TEL",
    "919000000000": "WHATSAPP",
    "Fashion & Apparel": "TAGLINE",
    "Your Brand": "BRAND_NAME",
}

LEFTOVER = re.compile(r"Your Brand|yourbrand|9000000000|Your City|Your\+City|Your State", re.I)

def hex_to_rgb(hex_code):
    h = str(hex_code).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    try:
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    except Exception:
        return (15, 59, 58)

def make_badge(path, initials, gold="#C9A24B", teal="#0F3B3A"):
    S = 512
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((8, 8, S - 8, S - 8), fill=gold)
    d.ellipse((28, 28, S - 28, S - 28), fill=teal)
    d.ellipse((44, 44, S - 44, S - 44), outline=gold, width=4)
    try:
        f = ImageFont.truetype(r"C:\Windows\Fonts\georgia.ttf", 200)
    except OSError:
        f = ImageFont.load_default()
    d.text((S / 2, S / 2), initials, font=f, fill=gold, anchor="mm")
    im.save(path)

def make_ignore_filter():
    pattern_ignore = shutil.ignore_patterns(
        "*.py", "*.md", "*.csv", "client*.json",
        ".git", "_tools", "scratch"
    )
    def _ignore(directory, contents):
        ignored = set(pattern_ignore(directory, contents))
        dir_path = pathlib.Path(directory)
        for name in contents:
            item = dir_path / name
            if name in {".git", "_tools", "scratch"}:
                ignored.add(name)
            elif name.lower().endswith(".mp4"):
                try:
                    # Skip stub reel mp4 files (e.g. placeholder stubs under 1KB)
                    if item.is_file() and item.stat().st_size < 1024:
                        ignored.add(name)
                except OSError:
                    pass
        return ignored
    return _ignore

def main(cfg_path):
    cfg_file = pathlib.Path(cfg_path)
    if not cfg_file.exists():
        sys.exit(f"Config file not found: {cfg_path}")
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))

    folder_name = cfg.get("folder")
    if not folder_name:
        sys.exit("Error: 'folder' is required in client config.")

    out = CLIENTS / folder_name
    if out.exists():
        shutil.rmtree(out)

    # 1. Copy template files, skipping scratch, .git, _tools, and stub reel mp4s
    shutil.copytree(TEMPLATE, out, ignore=make_ignore_filter())

    # 2. Check for missing required placeholder fields
    fields = cfg.get("fields", {})
    missing = [k for k in DUMMY.values() if k not in fields]
    if missing:
        print("WARNING: not provided (dummy text will remain):", missing)

    # 3. Replace dummy placeholder strings in code/markup
    for f in out.rglob("*"):
        if f.suffix in {".html", ".css", ".js"}:
            t = f.read_text(encoding="utf-8")
            for dummy, key in DUMMY.items():
                if key in fields:
                    t = t.replace(dummy, str(fields[key]))
            f.write_text(t, encoding="utf-8")

    # 4. Resolve theme and color overrides
    theme_name = cfg.get("theme", "").lower().strip()
    color_overrides = cfg.get("colors") or {}

    if theme_name in THEMES and theme_name != "classic":
        primary = THEMES[theme_name]["primary"]
        accent = THEMES[theme_name]["accent"]
        apply_theme = True
    elif color_overrides:
        primary = THEMES["classic"]["primary"]
        accent = THEMES["classic"]["accent"]
        apply_theme = True
    else:
        # "classic" or missing/empty without overrides = keep original colors
        primary = THEMES["classic"]["primary"]
        accent = THEMES["classic"]["accent"]
        apply_theme = False

    if "primary" in color_overrides and color_overrides["primary"]:
        primary = color_overrides["primary"]
        apply_theme = True
    if "accent" in color_overrides and color_overrides["accent"]:
        accent = color_overrides["accent"]
        apply_theme = True

    # 5. Append :root override to css/style.css if theme or color overrides are active
    if apply_theme:
        pr, pg, pb = hex_to_rgb(primary)
        ar, ag, ab = hex_to_rgb(accent)
        root_override = f"""
/* ==========================================================================
   Theme & Color Overrides (Preset: {theme_name or 'custom'})
   ========================================================================== */
:root {{
  --primary: {primary};
  --primary-dark: color-mix(in srgb, var(--primary) 75%, black);
  --primary-light: color-mix(in srgb, var(--primary) 75%, white);
  --primary-rgb: {pr}, {pg}, {pb};
  --accent: {accent};
  --accent-light: color-mix(in srgb, var(--accent) 75%, white);
  --accent-dark: color-mix(in srgb, var(--accent) 75%, black);
  --accent-secondary: color-mix(in srgb, var(--accent) 55%, black);
  --accent-rgb: {ar}, {ag}, {ab};
  --border-soft: color-mix(in srgb, var(--accent) 15%, var(--bg));
  --border-gold: color-mix(in srgb, var(--accent) 35%, transparent);
}}
"""
        css_file = out / "css" / "style.css"
        if css_file.exists():
            with open(css_file, "a", encoding="utf-8") as f:
                f.write(root_override)
            print(f"Applied theme override: theme='{theme_name}', primary={primary}, accent={accent}")

    # 6. Apply optional image_pack from D:\Clothing_Packs\<name>
    pack_name = cfg.get("image_pack")
    if pack_name:
        pack_dir = pathlib.Path(r"D:\Clothing_Packs") / pack_name
        if pack_dir.exists() and pack_dir.is_dir():
            dst_images = out / "assets" / "images"
            dst_images.mkdir(parents=True, exist_ok=True)
            if (pack_dir / "images").is_dir():
                shutil.copytree(pack_dir / "images", dst_images, dirs_exist_ok=True)
            elif (pack_dir / "assets" / "images").is_dir():
                shutil.copytree(pack_dir / "assets" / "images", dst_images, dirs_exist_ok=True)
            else:
                for img in pack_dir.iterdir():
                    if img.is_file() and img.suffix.lower() in {".webp", ".jpg", ".jpeg", ".png", ".svg"}:
                        shutil.copy2(img, dst_images / img.name)
            print(f"Applied image_pack '{pack_name}' from {pack_dir}")
        else:
            print(f"WARNING: image_pack not found: {pack_dir}")

    # 7. Apply optional client assets_folder (overrides placeholders and image packs)
    assets = cfg.get("assets_folder")
    if assets:
        assets_path = pathlib.Path(assets)
        if assets_path.exists() and assets_path.is_dir():
            shutil.copytree(assets_path, out / "assets", dirs_exist_ok=True)
            print(f"Applied client assets from {assets_path}")
        else:
            print(f"WARNING: assets_folder not found: {assets_path}")

    # 8. Logo resolution: custom file > file in assets_folder > auto monogram badge
    logo_dst = out / "assets" / "images" / "logo-badge.png"
    custom_logo = cfg.get("logo")
    if custom_logo and pathlib.Path(custom_logo).exists():
        shutil.copy(custom_logo, logo_dst)
        print(f"Applied custom logo from {custom_logo}")
    elif not (assets and (pathlib.Path(assets) / "images" / "logo-badge.png").exists()):
        brand_name = fields.get("BRAND_NAME", "Your Brand")
        words = brand_name.split()
        initials = "".join(w[0] for w in words[:2]).upper() if words else "YB"
        make_badge(logo_dst, initials, gold=accent, teal=primary)
        print(f"Generated monogram logo badge '{initials}' (accent={accent}, primary={primary})")

    # 9. Verify leftover template text warnings
    leftover_count = 0
    for f in out.rglob("*"):
        if f.suffix in {".html", ".css", ".js"}:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if LEFTOVER.search(line):
                    print(f"LEFTOVER {f.relative_to(out)}:{n}: {line.strip()[:90]}")
                    leftover_count += 1
    if leftover_count == 0:
        print("Check passed: zero leftover template strings found.")

    # 10. Create zip archive
    shutil.make_archive(str(CLIENTS / folder_name), "zip", out)
    print("Done:", out, "+ zip")

if __name__ == "__main__":
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else "client.json"
    main(cfg_path)
